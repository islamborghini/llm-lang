use std::collections::HashSet;
use std::io::{self, Read};

fn main() -> io::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;

    let mut open_tickets = HashSet::new();
    let mut opened_before = HashSet::new();
    let mut reopens = 0usize;
    for line in input.lines() {
        let (id, event) = line.split_once(',').unwrap();
        if event == "open" {
            if open_tickets.insert(id) && !opened_before.insert(id) {
                reopens += 1;
            }
        } else {
            open_tickets.remove(id);
        }
    }

    println!("{}", open_tickets.len());
    println!("{reopens}");
    Ok(())
}
