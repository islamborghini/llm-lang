use std::collections::HashMap;
use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let input = input.to_lowercase();
    let mut counts = HashMap::new();
    let mut total = 0;
    for word in input.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
        total += 1;
    }
    let mut names: Vec<_> = counts.keys().copied().collect();
    names.sort_unstable();
    let (mut top_word, mut top_count) = ("", 0);
    for word in names {
        let count = counts[word];
        if count > top_count {
            top_word = word;
            top_count = count;
        }
    }
    println!("{total}\n{}\n{top_word}\n{top_count}", counts.len());
}
