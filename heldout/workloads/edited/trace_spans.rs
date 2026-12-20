use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let (mut peak, mut total, mut previous, mut longest) = (0, 0, 0, 0);
    let mut render = Vec::new();
    let mut exclusive = Vec::new();
    for row in input.lines() {
        let (timestamp, event) = row.split_once(' ').unwrap();
        let time: i64 = timestamp.parse().unwrap();
        if render.last() == Some(&true) {
            let elapsed = time - previous;
            total += elapsed;
            *exclusive.last_mut().unwrap() += elapsed;
        }
        if event.starts_with('+') {
            render.push(event == "+render");
            exclusive.push(0);
            peak = peak.max(render.len());
        } else {
            render.pop();
            longest = longest.max(exclusive.pop().unwrap());
        }
        previous = time;
    }
    println!("{peak}\n{total}\n{longest}");
}
