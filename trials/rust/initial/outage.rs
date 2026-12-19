use std::io::{self, Read};

fn main() -> io::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;

    let mut current = 0usize;
    let mut longest = 0;
    for reading in input.lines() {
        if reading == "DOWN" {
            current += 1;
            longest = longest.max(current);
        } else {
            current = 0;
        }
    }

    println!("{longest}");
    Ok(())
}
