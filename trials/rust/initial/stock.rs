use std::collections::HashMap;
use std::io::{self, Read};

fn main() -> io::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;

    let mut quantities = HashMap::new();
    for line in input.lines() {
        let (product, change) = line.split_once(',').unwrap();
        *quantities.entry(product).or_insert(0) += change.parse::<i64>().unwrap();
    }

    println!("{}", quantities.values().filter(|&&quantity| quantity < 0).count());
    Ok(())
}
