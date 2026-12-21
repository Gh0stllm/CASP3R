// Offline compiler only. Each returned byte string runs independently on the EVM.
use rayon::prelude::*;
use std::{
    env,
    fs::{self, File},
    io::{BufWriter, Read, Seek, SeekFrom, Write},
    path::PathBuf,
};
use tiny_keccak::{Hasher, Keccak};

const W: usize = 192;
const H: usize = 16;
const STRIP: usize = 15;
fn push2(c: &mut Vec<u8>, n: usize) {
    c.extend([0x61, (n >> 8) as u8, n as u8]);
}
fn mem(c: &mut Vec<u8>, r: usize, op: u8) {
    match r {
        0 => c.push(0x5f),
        1..=7 => c.extend([0x60, (r * 32) as u8]),
        _ => push2(c, r * 32),
    }
    c.push(op);
}

fn tile(matrix: &[u8], width: usize, id: usize) -> (Vec<u8>, [u8; 32]) {
    let across = width.div_ceil(W);
    let x = id % across * W;
    let y = id / across * H;
    let n = W.min(width - x);
    let mut words = [[0u16; W]; H];
    let mut weight = [[0i64; W]; H];
    let mut shift = [0u8; H];
    let mut bias = [0i64; H];
    for r in 0..H {
        for j in 0..n {
            let p = 2 * ((y + r) * width + x + j);
            let w = u16::from_le_bytes([matrix[p], matrix[p + 1]]);
            words[r][j] = w;
            if w & 32767 != 0 {
                let e = (w >> 7) & 255;
                assert!((89..=129).contains(&e));
                let m = (((w & 127) | 128) as i64) << (e - 89);
                weight[r][j] = if w < 32768 { m } else { -m };
            }
        }
        let lo = (*weight[r][..n].iter().min().unwrap()).min(0);
        let hi = *weight[r][..n].iter().max().unwrap();
        let mut s = 0;
        while (hi >> s) - (lo >> s) > 65535 {
            s += 1;
        }
        shift[r] = s;
        bias[r] = -(lo >> s);
        assert!((0..=65535).contains(&bias[r]));
    }
    // The low word of the stack is the running sum of inputs. Consume
    // activations with ADD once all rows have used them.
    let mut c = Vec::with_capacity(22528);
    c.push(0x5f);
    for base in (0..n).step_by(STRIP) {
        let end = (base + STRIP).min(n);
        for j in (base..end).rev() {
            push2(&mut c, j * 32);
            c.push(0x35)
        }
        for r in 0..H {
            if base == 0 {
                c.push(0x5f)
            } else {
                mem(&mut c, r, 0x51)
            }
            for j in base..end {
                let q = (weight[r][j] >> shift[r]) + bias[r];
                let b = u16::try_from(q).unwrap().to_be_bytes();
                c.extend([0x81 + (j - base) as u8, 0x61, b[0], b[1], 2, 1]);
            }
            mem(&mut c, r, 0x52);
        }
        c.extend((base..end).map(|_| 1));
    }
    for r in 0..H {
        // Undo the bias and shift, then restore each nonzero remainder.
        c.push(0x80);
        push2(&mut c, bias[r] as usize);
        c.push(2);
        mem(&mut c, r, 0x51);
        c.extend([3, 0x60, shift[r], 0x1b]);
        for j in 0..n {
            let m = weight[r][j] & ((1i64 << shift[r]) - 1);
            if m != 0 {
                push2(&mut c, 32 * j);
                c.push(0x35);
                c.push(0x63);
                c.extend(u32::try_from(m).unwrap().to_be_bytes());
                c.extend([2, 1]);
            }
        }
        mem(&mut c, r, 0x52);
    }
    c.push(0x50);
    push2(&mut c, H * 32);
    c.extend([0x5f, 0xf3]);
    assert!(c.len() <= 24576);
    audit(&c, &words, n);
    let mut k = Keccak::v256();
    k.update(&c);
    let mut digest = [0; 32];
    k.finalize(&mut digest);
    (c, digest)
}

// Independently parse every instruction, then expand original BF16 as f32
// and compare the exact scaled coefficients, including sparse low bits.
fn audit(code: &[u8], words: &[[u16; W]; H], n: usize) {
    let mut it = code.iter().copied().peekable();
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
    macro_rules! arg {
        () => {{
            let op = take!();
            assert!((0x5f..=0x63).contains(&op));
            let mut val = 0usize;
            for _ in 0x5f..op {
                val = val * 256 + take!() as usize
            }
            val
        }};
    }
    expect!(0x5f);
    for base in (0..n).step_by(STRIP) {
        let stop = (base + STRIP).min(n);
        for j in (base..stop).rev() {
            assert_eq!(arg!(), 32 * j);
            expect!(0x35)
        }
        for r in 0..H {
            if base == 0 {
                expect!(0x5f)
            } else {
                assert_eq!(arg!(), 32 * r);
                expect!(0x51)
            }
            for j in base..stop {
                expect!(0x80 + (j - base + 1) as u8);
                expect!(0x61);
                decoded[r][j] = u16::from_be_bytes([take!(), take!()]) as i64;
                expect!(2);
                expect!(1);
            }
            assert_eq!(arg!(), 32 * r);
            expect!(0x52);
        }
        for _ in base..stop {
            expect!(1)
        }
    }
    for r in 0..H {
        expect!(0x80);
        let b = arg!() as i64;
        expect!(2);
        assert_eq!(arg!(), 32 * r);
        expect!(0x51);
        expect!(3);
        let s = arg!();
        assert!(s <= 32 && b <= 65535);
        expect!(0x1b);
        for m in &mut decoded[r][..n] {
            *m = (*m - b) << s;
        }
        loop {
            let offset = arg!();
            match take!() {
                0x52 => {
                    assert_eq!(offset, r * 32);
                    break;
                }
                0x35 => {
                    assert!(offset % 32 == 0 && offset / 32 < n);
                    let m = arg!() as i64;
                    assert!(m > 0 && m < 1 << s);
                    decoded[r][offset / 32] += m;
                    expect!(2);
                    expect!(1);
                }
                _ => panic!("bad correction"),
            }
        }
        for j in 0..n {
            let exact = f32::from_bits((words[r][j] as u32) << 16) as f64 * (1u64 << 45) as f64;
            assert!(decoded[r][j].abs() < 1 << 48);
            assert_eq!(exact, decoded[r][j] as f64);
        }
    }
    expect!(0x50);
    assert_eq!(arg!(), H * 32);
    expect!(0x5f);
    expect!(0xf3);
    assert!(it.next().is_none());
}
fn main() {
    let cache = PathBuf::from(env::var_os("K2CACHE").unwrap());
    let out = cache.join("tiles20");
    let mut f = File::open(cache.join("restored.safetensors")).unwrap();
    // Stream mode consumes a pinned plan on stdin, emits length, code,
    // and Keccak digest per tile, and never opens a cache output file.
    let stream = env::args().nth(1).as_deref() == Some("--stream");
    let mut plan = String::new();
    let dest: Box<dyn Write> = if stream {
        std::io::stdin().read_to_string(&mut plan).unwrap();
        Box::new(std::io::stdout().lock())
    } else {
        plan = fs::read_to_string(out.join("plan")).unwrap();
        Box::new(File::create(out.join("data.part")).unwrap())
    };
    let mut data = BufWriter::with_capacity(1 << 20, dest);
    let mut hashes = if stream {
        None
    } else {
        Some(BufWriter::new(
            File::create(out.join("hashes.part")).unwrap(),
        ))
    };
    let (mut total, mut bytes, mut max) = (0usize, 0usize, 0usize);
    for line in plan.lines() {
        let [off, w, h]: [usize; 3] = line
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect::<Vec<_>>()
            .try_into()
            .unwrap();
        assert!(w % 64 == 0 && h % 64 == 0);
        f.seek(SeekFrom::Start(off as u64)).unwrap();
        let mut matrix = vec![0; w * h * 2];
        f.read_exact(&mut matrix).unwrap();
        let n = w.div_ceil(W) * (h / H);
        for first in (0..n).step_by(1024) {
            let batch: Vec<_> = (first..n.min(first + 1024))
                .into_par_iter()
                .map(|i| tile(&matrix, w, i))
                .collect();
            for (c, k) in batch {
                data.write_all(&(c.len() as u16).to_be_bytes()).unwrap();
                data.write_all(&c).unwrap();
                if let Some(h) = hashes.as_mut() {
                    h.write_all(&k).unwrap()
                } else {
                    data.write_all(&k).unwrap()
                }
                total += 1;
                bytes += c.len();
                max = max.max(c.len());
            }
        }
    }

    data.flush().unwrap();
    assert_eq!(total, 320640);
    if let Some(mut h) = hashes {
        h.flush().unwrap();
        println!("{total} {bytes} {max}");
    }
}
