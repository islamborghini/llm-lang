use std::io::{self, Read};

fn main() -> io::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;

    let mut current = 0usize;
    let mut current_start = 0;
    let mut longest = 0;
    let mut longest_start = 0;
    for (index, reading) in input.lines().enumerate() {
        if reading == "DOWN" {
            if current == 0 {
                current_start = index + 1;
            }
            current += 1;
            if current > longest {
                longest = current;
                longest_start = current_start;
            }
        } else if reading == "UP" {
            current = 0;
        }
    }

    println!("{longest}");
    println!("{longest_start}");
    Ok(())
}
