use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut rows = input.lines();
    let switch: i64 = rows.next().unwrap().parse().unwrap();
    let (mut cost_a, mut cost_b) = (0, 0);
    let (mut changes_a, mut changes_b) = (0, 0);
    for row in rows {
        let (batch_a, batch_b) = row.split_once(' ').unwrap();
        let batch_a: i64 = batch_a.parse().unwrap();
        let batch_b: i64 = batch_b.parse().unwrap();
        let (next_a, next_changes_a) = (cost_a, changes_a).min((cost_b + switch, changes_b + 1));
        let (next_b, next_changes_b) = (cost_b, changes_b).min((cost_a + switch, changes_a + 1));
        (cost_a, cost_b) = (next_a + batch_a, next_b + batch_b);
        (changes_a, changes_b) = (next_changes_a, next_changes_b);
    }
    let (cost, changes) = (cost_a, changes_a).min((cost_b, changes_b));
    println!("{cost}\n{changes}");
}
