use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let (mut paid, mut units, mut net_cents) = (0, 0, 0);
    for row in input.lines() {
        if row.is_empty() || row.starts_with("region,") {
            continue;
        }
        let mut fields = row.split(',').skip(1);
        if fields.next().unwrap() == "paid" {
            let quantity: i64 = fields.next().unwrap().parse().unwrap();
            let unit_cents: i64 = fields.next().unwrap().parse().unwrap();
            let refund_cents: i64 = fields.next().unwrap().parse().unwrap();
            paid += 1;
            units += quantity;
            net_cents += quantity * unit_cents - refund_cents;
        }
    }
    println!("{paid}\n{units}\n{net_cents}");
}
