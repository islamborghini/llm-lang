use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let (mut occupied, mut blocks, mut end, mut longest) = (0, 0, 0, 0);
    for row in input.lines() {
        let (start, stop) = row.split_once(' ').unwrap();
        let start: i64 = start.parse().unwrap();
        let stop: i64 = stop.parse().unwrap();
        if blocks == 0 || start > end {
            if blocks > 0 {
                longest = longest.max(start - end);
            }
            blocks += 1;
            occupied += stop - start;
            end = stop;
        } else if stop > end {
            occupied += stop - end;
            end = stop;
        }
    }
    println!("{occupied}\n{blocks}\n{longest}");
}
