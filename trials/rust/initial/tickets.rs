use std::collections::HashSet;
use std::io::{self, Read};

fn main() -> io::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;

    let mut open_tickets = HashSet::new();
    for line in input.lines() {
        let (id, event) = line.split_once(',').unwrap();
        if event == "open" {
            open_tickets.insert(id);
        } else {
            open_tickets.remove(id);
        }
    }

    println!("{}", open_tickets.len());
    Ok(())
}
