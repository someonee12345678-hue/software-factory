//! Dependency-free compiler smoke test. Not a Ladybird or Rex integration.
pub fn bounded_slice(bytes: &[u8], limit: usize) -> &[u8] {
    &bytes[..bytes.len().min(limit)]
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn limits_and_prefixes() {
        let bytes: Vec<u8> = (0..255).collect();
        for len in 0..=bytes.len() {
            for bound in 0..=256 {
                let input = &bytes[..len];
                let result = bounded_slice(input, bound);
                assert!(result.len() <= bound);
                assert!(input.starts_with(result));
                assert_eq!(result.len(), len.min(bound));
            }
        }
    }
}
