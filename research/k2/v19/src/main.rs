// Offline compiler only. Each returned byte string runs independently on the EVM.
use rayon::prelude::*;
use std::{
    env,
    fs::{self, File},
    io::{BufWriter, Read, Seek, SeekFrom, Write},
    path::PathBuf,
};
use tiny_keccak::{Hasher, Keccak};

const W: usize = 128;
const H: usize = 16;
const STRIP: usize = 15;
fn push2(code: &mut Vec<u8>, n: usize) {
    code.extend([0x61, (n >> 8) as u8, n as u8])
}

fn tile(matrix: &[u8], width: usize, id: usize, uniform: bool) -> (Vec<u8>, [u8; 32]) {
    let x = id % (width / W) * W;
    let y = id / (width / W) * H;
    let mut values = [[0u64; W]; H];
    let mut words = [[0u16; W]; H];
    let mut shift = [0u8; H];
    for r in 0..H {
        let mut any = 0;
        for j in 0..W {
            let p = 2 * ((y + r) * width + x + j);
            let w = u16::from_le_bytes([matrix[p], matrix[p + 1]]);
            words[r][j] = w;
            if w & 32767 != 0 {
                let e = (w >> 7) & 255;
                assert!((89..=129).contains(&e));
                let m = (((w & 127) | 128) as u64) << (e - 89);
                any |= m;
                values[r][j] = m;
            }
        }
        shift[r] = any.trailing_zeros().min(47) as u8;
    }
    let mut c = Vec::with_capacity(18000);
    let mut neg = [false; H];
    // Optional uniform fold. A row offset B makes every multiplier nonnegative.
    // The word below the activations holds the running sum of all inputs.
    let mut bias = [0u64; H];
    let mut width_bytes = [0usize; H];
    if uniform {
        c.push(0x5f);
        for r in 0..H {
            let mut pos = 0;
            for j in 0..W {
                let m = values[r][j] >> shift[r];
                if words[r][j] >= 32768 {
                    bias[r] = bias[r].max(m)
                } else {
                    pos = pos.max(m)
                }
            }
            width_bytes[r] = (64 - (bias[r] + pos).leading_zeros() as usize)
                .div_ceil(8)
                .max(2);
        }
    }
    for base in (0..W).step_by(STRIP) {
        let end = (base + STRIP).min(W);
        for j in (base..end).rev() {
            push2(&mut c, j * 32);
            c.push(0x35)
        }
        for r in 0..H {
            if base == 0 {
                c.push(0x5f)
            } else {
                push2(&mut c, r * 32);
                c.push(0x51)
            }
            for j in base..end {
                let m = values[r][j] >> shift[r];
                let sign = words[r][j] >= 32768;
                let (coefficient, n, op) = if uniform {
                    (
                        if sign { bias[r] - m } else { bias[r] + m },
                        width_bytes[r],
                        1,
                    )
                } else {
                    // SUB is product minus accumulator. Fix the carried sign at the end.
                    (
                        m,
                        (64 - m.leading_zeros() as usize).div_ceil(8),
                        if sign == neg[r] { 1 } else { 3 },
                    )
                };
                neg[r] = sign;
                c.extend([0x81 + (j - base) as u8, 0x5f + n as u8]);
                c.extend_from_slice(&coefficient.to_be_bytes()[8 - n..]);
                c.extend([2, op]);
            }
            if end == W && !uniform {
                if neg[r] {
                    c.extend([0x5f, 3])
                }
                c.extend([0x60, shift[r], 0x1b]);
            }
            push2(&mut c, r * 32);
            c.push(0x52);
        }
        c.extend((base..end).map(|_| if uniform { 1 } else { 0x50 }));
    }
    if uniform {
        for r in 0..H {
            // SUB takes the stored subtotal minus B times the sum of inputs.
            c.extend([0x80, 0x65]);
            c.extend_from_slice(&bias[r].to_be_bytes()[2..]);
            c.push(2);
            push2(&mut c, r * 32);
            c.extend([0x51, 3, 0x60, shift[r], 0x1b]);
            push2(&mut c, r * 32);
            c.push(0x52);
        }
        c.push(0x50);
    }
    push2(&mut c, H * 32);
    c.extend([0x5f, 0xf3]);
    assert!(c.len() <= 24576);
    audit(&c, &words, uniform);
    let mut k = Keccak::v256();
    k.update(&c);
    let mut digest = [0; 32];
    k.finalize(&mut digest);
    (c, digest)
}

// Parse the actual instructions. Derive the sign from ADD/SUB and check each
// reconstructed coefficient against the directly expanded original BF16 word.
fn audit(code: &[u8], words: &[[u16; W]; H], uniform: bool) {
    let mut it = code.iter().copied();
    let mut sign = [false; H];
    let mut decoded = [[0i64; W]; H];
    macro_rules! take {
        () => {
            it.next().unwrap()
        };
    }
    macro_rules! expect {
        ($e:expr) => {
            assert_eq!(take!(), $e)
        };
    }
    macro_rules! offset {
        ($i:expr) => {{
            expect!(0x61);
            assert_eq!(u16::from_be_bytes([take!(), take!()]) as usize, 32 * ($i));
        }};
    }
    if uniform {
        expect!(0x5f)
    }
    let mut scales = [0u8; H];
    for base in (0..W).step_by(STRIP) {
        let stop = (base + STRIP).min(W);
        for j in (base..stop).rev() {
            offset!(j);
            expect!(0x35)
        }
        for r in 0..H {
            if base == 0 {
                expect!(0x5f)
            } else {
                offset!(r);
                expect!(0x51)
            }
            for j in base..stop {
                expect!(0x80 + (j - base + 1) as u8);
                let n = take!();
                assert!((0x5f..=0x66).contains(&n));
                let mut m = 0i64;
                for _ in 0x5f..n {
                    m = (m << 8) + take!() as i64
                }
                expect!(2);
                match take!() {
                    1 => {}
                    3 if !uniform => sign[r] = !sign[r],
                    _ => panic!("bad fold"),
                }
                decoded[r][j] = if sign[r] { -m } else { m };
            }
            if stop == W && !uniform {
                if sign[r] {
                    expect!(0x5f);
                    expect!(3)
                }
                expect!(0x60);
                scales[r] = take!();
                expect!(0x1b);
            }
            offset!(r);
            expect!(0x52);
        }
        for _ in base..stop {
            expect!(if uniform { 1 } else { 0x50 })
        }
    }
    if uniform {
        for r in 0..H {
            expect!(0x80);
            expect!(0x65);
            let mut bias = 0i64;
            for _ in 0..6 {
                bias = bias * 256 + take!() as i64
            }
            expect!(2);
            offset!(r);
            expect!(0x51);
            expect!(3);
            expect!(0x60);
            scales[r] = take!();
            expect!(0x1b);
            offset!(r);
            expect!(0x52);
            for m in &mut decoded[r] {
                *m -= bias
            }
        }
        expect!(0x50);
    }
    for r in 0..H {
        let s = scales[r];
        assert!(s < 48);
        for j in 0..W {
            let exact = f32::from_bits((words[r][j] as u32) << 16) as f64 * (1u64 << 45) as f64;
            let scaled = (decoded[r][j] as i128) << s;
            assert!(scaled.abs() < 1 << 48);
            assert_eq!(exact, scaled as f64);
        }
    }
    offset!(H);
    expect!(0x5f);
    expect!(0xf3);
    assert!(it.next().is_none());
}

fn main() {
    let cache = PathBuf::from(env::var_os("K2CACHE").unwrap());
    let uniform = env::args().nth(1).as_deref() == Some("uniform");
    let out = cache.join(if uniform { "tiles19u" } else { "tiles19" });
    let mut f = File::open(cache.join("restored.safetensors")).unwrap();
    let mut data = BufWriter::with_capacity(1 << 22, File::create(out.join("data.part")).unwrap());
    let mut hashes = BufWriter::new(File::create(out.join("hashes.part")).unwrap());
    let (mut total, mut bytes, mut max) = (0usize, 0usize, 0usize);
    for line in fs::read_to_string(out.join("plan")).unwrap().lines() {
        let [off, w, h]: [usize; 3] = line
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect::<Vec<_>>()
            .try_into()
            .unwrap();
        assert!(w % W == 0 && h % 64 == 0);
        f.seek(SeekFrom::Start(off as u64)).unwrap();
        let mut matrix = vec![0; w * h * 2];
        f.read_exact(&mut matrix).unwrap();
        let n = w * h / (W * H);
        for first in (0..n).step_by(1024) {
            let batch: Vec<_> = (first..n.min(first + 1024))
                .into_par_iter()
                .map(|i| tile(&matrix, w, i, uniform))
                .collect();
            for (c, k) in batch {
                data.write_all(&(c.len() as u16).to_be_bytes()).unwrap();
                data.write_all(&c).unwrap();
                hashes.write_all(&k).unwrap();
                total += 1;
                bytes += c.len();
                max = max.max(c.len());
            }
        }
    }
    assert_eq!(total, 478272);
    data.flush().unwrap();
    hashes.flush().unwrap();
    println!("{total} {bytes} {max}");
}
