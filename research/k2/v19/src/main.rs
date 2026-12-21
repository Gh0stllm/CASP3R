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

fn tile(matrix: &[u8], width: usize, id: usize) -> (Vec<u8>, [u8; 32]) {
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
                let n = (64 - m.leading_zeros() as usize).div_ceil(8);
                c.extend([0x81 + (j - base) as u8, 0x5f + n as u8]);
                c.extend_from_slice(&m.to_be_bytes()[8 - n..]);
                // SUB is product minus old accumulator. Carry the last sign
                // separately in the compiler and fix it once per output row.
                let s = words[r][j] >= 32768;
                c.extend([2, if s == neg[r] { 1 } else { 3 }]);
                neg[r] = s;
            }
            if end == W {
                if neg[r] {
                    c.extend([0x5f, 3])
                }
                c.extend([0x60, shift[r], 0x1b]);
            }
            push2(&mut c, r * 32);
            c.push(0x52);
        }
        c.extend((base..end).map(|_| 0x50));
    }
    push2(&mut c, H * 32);
    c.extend([0x5f, 0xf3]);
    assert!(c.len() <= 24576);
    audit(&c, &words);
    let mut k = Keccak::v256();
    k.update(&c);
    let mut digest = [0; 32];
    k.finalize(&mut digest);
    (c, digest)
}

// Parse the actual instructions. Derive the sign from ADD/SUB and check each
// reconstructed coefficient against the directly expanded original BF16 word.
fn audit(code: &[u8], words: &[[u16; W]; H]) {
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
                assert!((0x5f..=0x65).contains(&n));
                let mut m = 0i64;
                for _ in 0x5f..n {
                    m = (m << 8) + take!() as i64
                }
                expect!(2);
                match take!() {
                    1 => {}
                    3 => sign[r] = !sign[r],
                    _ => panic!("bad fold"),
                }
                decoded[r][j] = if sign[r] { -m } else { m };
            }
            if stop == W {
                if sign[r] {
                    expect!(0x5f);
                    expect!(3)
                }
                expect!(0x60);
                let s = take!();
                assert!(s < 48);
                expect!(0x1b);
                for j in 0..W {
                    let exact =
                        f32::from_bits((words[r][j] as u32) << 16) as f64 * (1u64 << 45) as f64;
                    let scaled = (decoded[r][j] as i128) << s;
                    assert!(scaled.abs() < 1 << 48);
                    assert_eq!(exact, scaled as f64);
                }
            }
            offset!(r);
            expect!(0x52);
        }
        for _ in base..stop {
            expect!(0x50)
        }
    }
    offset!(H);
    expect!(0x5f);
    expect!(0xf3);
    assert!(it.next().is_none());
}

fn main() {
    let cache = PathBuf::from(env::var_os("K2CACHE").unwrap());
    let out = cache.join("tiles19");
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
                .map(|i| tile(&matrix, w, i))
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
