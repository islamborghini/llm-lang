use std::collections::{HashMap, HashSet};
use std::io::{self, Read};

fn main() -> io::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;

    let mut quantities = HashMap::new();
    let mut ever_negative = HashSet::new();
    for line in input.lines() {
        let (product, change) = line.split_once(',').unwrap();
        let quantity = quantities.entry(product).or_insert(0);
        *quantity += change.parse::<i64>().unwrap();
        if *quantity < 0 {
            ever_negative.insert(product);
        }
    }

    println!("{}", quantities.values().filter(|&&quantity| quantity < 0).count());
    println!("{}", ever_negative.len());
    Ok(())
}
