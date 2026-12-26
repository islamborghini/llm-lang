use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut rows = input.lines();
    let (_, cutoff) = rows.next().unwrap().split_once(' ').unwrap();
    let cutoff = cutoff.parse::<i64>().unwrap();
    let weights: Vec<i64> = rows.next().unwrap().split(' ').map(|field| field.parse().unwrap()).collect();
    let (mut ranked, mut best, mut ties) = (0, None, 0);
    for row in rows {
        let mut fields = row.split(' ');
        let mut score = 0;
        while let Some(index) = fields.next() {
            let index = index.parse::<usize>().unwrap();
            let value = fields.next().unwrap().parse::<i64>().unwrap();
            score += weights[index] * value;
        }
        ranked += usize::from(score >= cutoff);
        match best {
            Some(previous) if score == previous => ties += 1,
            Some(previous) if score < previous => {}
            _ => {
                best = Some(score);
                ties = 1;
            }
        }
    }
    println!("{ranked}\n{}\n{ties}", best.unwrap_or(0));
}
