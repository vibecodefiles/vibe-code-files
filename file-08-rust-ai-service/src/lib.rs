//! The rules that decide which requests may reach the AI. No web framework is needed to test them.
use std::collections::HashMap;
use std::time::{Duration, Instant};

pub const MAX_CHARS: usize = 4_000;

#[derive(Debug, PartialEq)]
pub enum Refused {
    Empty,
    TooLong,
    TooMany { wait_seconds: u64 },
}

/// Checks the text before it costs any money.
pub fn check_text(text: &str) -> Result<&str, Refused> {
    let text = text.trim();
    if text.is_empty() {
        return Err(Refused::Empty);
    }
    if text.chars().count() > MAX_CHARS {
        return Err(Refused::TooLong);
    }
    Ok(text)
}

/// Allows a fixed number of requests for each user in each time window.
pub struct Limiter {
    limit: u32,
    window: Duration,
    users: HashMap<String, (Instant, u32)>,
}

impl Limiter {
    pub fn new(limit: u32, window: Duration) -> Self {
        Self { limit, window, users: HashMap::new() }
    }

    pub fn allow(&mut self, user: &str, now: Instant) -> Result<(), Refused> {
        let window = self.window;
        self.users.retain(|_, (start, _)| now.duration_since(*start) < window); // forgets old users
        let (start, count) = self.users.entry(user.to_owned()).or_insert((now, 0));
        if *count >= self.limit {
            let left = window - now.duration_since(*start);
            return Err(Refused::TooMany { wait_seconds: left.as_secs().max(1) });
        }
        *count += 1;
        Ok(())
    }

    pub fn users_in_memory(&self) -> usize {
        self.users.len()
    }
}

/// Only these errors are worth one more try.
pub fn should_retry(status: u16) -> bool {
    matches!(status, 429 | 500 | 502 | 503 | 504)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty_text_is_refused() {
        assert_eq!(check_text("   \n"), Err(Refused::Empty));
    }

    #[test]
    fn long_text_is_refused_in_any_language() {
        assert!(check_text(&"é".repeat(MAX_CHARS)).is_ok());
        assert_eq!(check_text(&"é".repeat(MAX_CHARS + 1)), Err(Refused::TooLong));
    }

    #[test]
    fn a_user_cannot_pass_the_limit() {
        let (mut limiter, now) = (Limiter::new(2, Duration::from_secs(60)), Instant::now());
        assert!(limiter.allow("sara", now).is_ok());
        assert!(limiter.allow("sara", now).is_ok());
        assert_eq!(limiter.allow("sara", now + Duration::from_secs(20)), Err(Refused::TooMany { wait_seconds: 40 }));
    }

    #[test]
    fn one_user_does_not_block_another() {
        let (mut limiter, now) = (Limiter::new(1, Duration::from_secs(60)), Instant::now());
        assert!(limiter.allow("sara", now).is_ok());
        assert!(limiter.allow("omar", now).is_ok());
    }

    #[test]
    fn the_limit_resets_and_old_users_are_forgotten() {
        let (mut limiter, now) = (Limiter::new(1, Duration::from_secs(60)), Instant::now());
        limiter.allow("sara", now).unwrap();
        limiter.allow("omar", now).unwrap();
        assert!(limiter.allow("sara", now + Duration::from_secs(61)).is_ok());
        assert_eq!(limiter.users_in_memory(), 1);
    }

    #[test]
    fn a_wrong_key_is_not_retried() {
        assert!(should_retry(503));
        assert!(!should_retry(401));
    }
}
