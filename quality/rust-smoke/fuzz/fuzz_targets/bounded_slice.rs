#![no_main]
use libfuzzer_sys::fuzz_target;
use factory_rust_smoke::bounded_slice;

fuzz_target!(|data: &[u8]| {
    let (limit, bytes) = match data.split_first() {
        Some((limit, bytes)) => (usize::from(*limit), bytes),
        None => (0, &[][..]),
    };
    let got = bounded_slice(bytes, limit);
    assert_eq!(got.len(), bytes.len().min(limit));
    assert!(bytes.starts_with(got));
});
