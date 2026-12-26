use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut rows = input.lines();
    let count = rows.next().unwrap().parse::<usize>().unwrap();
    let mut digits = vec![[0; 10]];
    let mut rates = vec![-1];
    for row in rows.by_ref().take(count) {
        let (prefix, rate) = row.split_once(' ').unwrap();
        let mut node = 0;
        for digit in prefix.bytes().map(|digit| (digit - b'0') as usize) {
            let mut child = digits[node][digit];
            if child == 0 {
                child = rates.len();
                digits[node][digit] = child;
                rates.push(-1);
                digits.push([0; 10]);
            }
            node = child;
        }
        rates[node] = rate.parse::<i64>().unwrap();
    }

    let (mut total, mut matched, mut exact) = (0, 0, 0);
    for address in rows {
        let mut node = 0;
        let mut rate = -1;
        for digit in address.bytes().map(|digit| (digit - b'0') as usize) {
            node = digits[node][digit];
            if node == 0 {
                break;
            }
            if rates[node] >= 0 {
                rate = rates[node];
            }
        }
        if node != 0 && rates[node] >= 0 {
            exact += 1;
        }
        if rate >= 0 {
            total += rate;
            matched += 1;
        }
    }
    println!("{total}\n{matched}\n{exact}");
}
