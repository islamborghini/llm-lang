use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut rows = input.lines();
    let count = rows.next().unwrap().parse::<usize>().unwrap();
    let (mut thresholds, mut fees) = (Vec::with_capacity(count), Vec::with_capacity(count));
    for row in rows.by_ref().take(count) {
        let (threshold, fee) = row.split_once(' ').unwrap();
        thresholds.push(threshold.parse::<i64>().unwrap());
        fees.push(fee.parse::<i64>().unwrap());
    }
    let (mut total, mut highest) = (0, 0);
    for row in rows {
        let weight = row.parse::<i64>().unwrap();
        let index = thresholds.partition_point(|&threshold| threshold <= weight) - 1;
        total += fees[index];
        highest += usize::from(index == count - 1);
    }
    println!("{total}\n{highest}");
}
