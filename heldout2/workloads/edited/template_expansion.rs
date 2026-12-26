use std::collections::HashMap;
use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut rows = input.lines();
    let count = rows.next().unwrap().parse::<usize>().unwrap();
    let mut lengths = HashMap::with_capacity(count);
    for row in rows.by_ref().take(count) {
        let (name, value) = row.split_once(' ').unwrap();
        lengths.insert(name, value.chars().count());
    }

    let (mut written, mut undefined, mut long) = (0, 0, 0);
    for row in rows {
        let mut length = 0;
        for (index, part) in row.split('|').enumerate() {
            if index % 2 == 0 {
                length += part.chars().count();
            } else if let Some(value) = lengths.get(part) {
                length += value;
            } else {
                undefined += 1;
            }
        }
        written += length;
        long += usize::from(length > 80);
    }
    println!("{written}\n{undefined}\n{long}");
}
