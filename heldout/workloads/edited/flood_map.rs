use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut rows = input.lines();
    let pitch = rows.next().unwrap().parse::<usize>().unwrap() + 2;
    let mut grid = Vec::with_capacity(input.len() / 2 + pitch * 2);
    grid.resize(pitch, 0u8);
    for row in rows {
        grid.push(0);
        grid.extend(row.split(' ').map(|cell| cell.as_bytes()[0] - b'0'));
        grid.push(0);
    }
    grid.resize(grid.len() + pitch, 0);
    let steps = [-(pitch as isize), -1, 1, pitch as isize];

    let (mut regions, mut largest, mut largest_perimeter) = (0, 0, 0);
    let mut queue = Vec::new();
    for start in pitch..grid.len() - pitch {
        if grid[start] != 1 {
            continue;
        }
        regions += 1;
        grid[start] = 2;
        queue.clear();
        queue.push(start);
        let mut head = 0;
        let mut perimeter = 0;
        while head < queue.len() {
            let cell = queue[head];
            head += 1;
            for step in steps {
                let neighbor = cell.wrapping_add_signed(step);
                if grid[neighbor] == 1 {
                    grid[neighbor] = 2;
                    queue.push(neighbor);
                } else if grid[neighbor] == 0 {
                    perimeter += 1;
                }
            }
        }
        largest = largest.max(queue.len());
        largest_perimeter = largest_perimeter.max(perimeter);
    }
    println!("{regions}\n{largest}\n{largest_perimeter}");
}
