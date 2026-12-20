use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let (mut peak, mut total, mut previous) = (0, 0, 0);
    let mut render = Vec::new();
    for row in input.lines() {
        let (timestamp, event) = row.split_once(' ').unwrap();
        let time: i64 = timestamp.parse().unwrap();
        if render.last() == Some(&true) {
            total += time - previous;
        }
        if event.starts_with('+') {
            render.push(event == "+render");
            peak = peak.max(render.len());
        } else {
            render.pop();
        }
        previous = time;
    }
    println!("{peak}\n{total}");
}
