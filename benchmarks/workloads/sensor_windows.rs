use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut ring = [0; 32];
    let (mut rolling, mut windows, mut alerts, mut peak) = (0_i64, 0, 0, 0);
    for (index, row) in input.lines().filter(|row| !row.is_empty()).enumerate() {
        let sample = row.parse::<i64>().unwrap();
        let pos = index % 32;
        rolling += sample - ring[pos];
        ring[pos] = sample;
        if index >= 31 {
            windows += 1;
            let average = rolling.div_euclid(32);
            if average >= 50 {
                alerts += 1;
            }
            if windows == 1 || average > peak {
                peak = average;
            }
        }
    }
    println!("{windows}\n{alerts}\n{peak}");
}
