//! M22.1 caller. No other reader runs while Crossterm owns the terminal.
use crossterm::terminal::supports_keyboard_enhancement;
use std::io::{self, IsTerminal, Write};
use std::time::Instant;

fn emit(data: &[u8]) -> io::Result<()> {
    let mut out = io::stdout().lock();
    out.write_all(data)?;
    out.flush()
}

fn main() -> io::Result<()> {
    let inside = match std::env::args().nth(1).as_deref() {
        Some("inside") => true,
        Some("before") => false,
        _ => panic!("expected before or inside"),
    };
    assert!(io::stdin().is_terminal() && io::stdout().is_terminal());
    let start = Instant::now();
    let begin = || {
        emit(b"\x1b[?2026h")?;
        Ok::<_, io::Error>(start.elapsed().as_nanos())
    };
    // [LAW:no-ambient-temporal-coupling] The open is the only operation moved across the call.
    let opened;
    let call;
    let result;
    let returned;
    if inside {
        opened = begin()?;
        call = start.elapsed().as_nanos();
        result = supports_keyboard_enhancement();
        returned = start.elapsed().as_nanos();
    } else {
        call = start.elapsed().as_nanos();
        result = supports_keyboard_enhancement();
        returned = start.elapsed().as_nanos();
        opened = begin()?;
    }
    emit(b"\r\nFrame ready\r\n")?;
    let frame = start.elapsed().as_nanos();
    emit(b"\x1b[?2026l")?;
    let closed = start.elapsed().as_nanos();

    // [LAW:no-silent-failure] Preserve the third outcome instead of folding an error into false.
    let status = match result {
        Ok(true) => "supported".to_owned(),
        Ok(false) => "unsupported".to_owned(),
        Err(e) => format!("error {:?} {}", e.kind(), e),
    };
    eprintln!("{opened} {call} {returned} {frame} {closed} {status}");
    Ok(())
}
