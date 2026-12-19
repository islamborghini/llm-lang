use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let (mut requests, mut failures, mut failure_bytes) = (0, 0, 0);
    for row in input.lines().filter(|row| !row.is_empty()) {
        let mut fields = row.split(' ').skip(3);
        let status: i64 = fields.next().unwrap().parse().unwrap();
        requests += 1;
        if status >= 500 {
            failures += 1;
            failure_bytes += fields.next().unwrap().parse::<i64>().unwrap();
        }
    }
    println!("{requests}\n{failures}\n{failure_bytes}");
}
