use std::{fmt, str::FromStr};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) struct Sid([u8; 68]);

impl Sid {
    pub(crate) fn from_bytes(bytes: &[u8]) -> Option<Self> {
        if bytes.len() < 8
            || bytes[0] != 1
            || !(1..=15).contains(&bytes[1])
            || bytes.len() != 8 + usize::from(bytes[1]) * 4
        {
            return None;
        }
        let mut value = [0; 68];
        value[..bytes.len()].copy_from_slice(bytes);
        Some(Self(value))
    }
    pub(crate) fn bytes(&self) -> &[u8] {
        &self.0[..8 + usize::from(self.0[1]) * 4]
    }
}

impl fmt::Display for Sid {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let authority = self.0[2..8]
            .iter()
            .fold(0u64, |value, byte| value << 8 | u64::from(*byte));
        write!(f, "S-1-{authority}")?;
        for part in self.bytes()[8..].as_chunks::<4>().0 {
            write!(f, "-{}", u32::from_le_bytes(*part))?;
        }
        Ok(())
    }
}

impl FromStr for Sid {
    type Err = ();
    fn from_str(text: &str) -> Result<Self, Self::Err> {
        let mut parts = text.strip_prefix("S-1-").ok_or(())?.split('-');
        let authority: u64 = parts.next().ok_or(())?.parse().map_err(|_| ())?;
        if authority >= 1 << 48 {
            return Err(());
        }
        let mut bytes = [0; 68];
        bytes[0] = 1;
        bytes[2..8].copy_from_slice(&authority.to_be_bytes()[2..]);
        let mut end = 8;
        for part in parts {
            let number: u32 = part.parse().map_err(|_| ())?;
            bytes
                .get_mut(end..end + 4)
                .ok_or(())?
                .copy_from_slice(&number.to_le_bytes());
            end += 4;
        }
        bytes[1] = ((end - 8) / 4) as u8;
        let sid = Self::from_bytes(&bytes[..end]).ok_or(())?;
        (sid.to_string() == text).then_some(sid).ok_or(())
    }
}
