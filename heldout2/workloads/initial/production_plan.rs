use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut rows = input.lines();
    let switch: i64 = rows.next().unwrap().parse().unwrap();
    let (mut cost_a, mut cost_b) = (0, 0);
    for row in rows {
        let (batch_a, batch_b) = row.split_once(' ').unwrap();
        let batch_a: i64 = batch_a.parse().unwrap();
        let batch_b: i64 = batch_b.parse().unwrap();
        (cost_a, cost_b) = (
            cost_a.min(cost_b + switch) + batch_a,
            cost_b.min(cost_a + switch) + batch_b,
        );
    }
    println!("{}", cost_a.min(cost_b));
}
