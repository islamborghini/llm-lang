fn ll_read() -> String {
    use std::io::Read;

    let mut input = String::new();
    std::io::stdin()
        .lock()
        .read_to_string(&mut input)
        .expect("could not read UTF-8 from stdin");
    input
}

fn ll_lines(value: &str) -> Vec<String> {
    value.lines().map(str::to_owned).collect()
}

fn ll_char_slices(value: &str) -> impl Iterator<Item = &str> {
    value.char_indices().map(move |(i, c)| &value[i..i + c.len_utf8()])
}

fn ll_split(value: &str, separator: &str) -> Vec<String> {
    ll_split_parts(value, separator).map(str::to_owned).collect()
}

fn ll_split_parts<'a>(value: &'a str, separator: &'a str) -> impl Iterator<Item = &'a str> + 'a {
    assert!(!separator.is_empty(), "split separator cannot be empty");
    value.split(separator)
}

fn ll_split_fields<'a, const N: usize>(mut parts: impl Iterator<Item = &'a str>) -> ([&'a str; N], usize) {
    let mut fields = [""; N];
    let mut len = 0;
    for field in &mut fields {
        let Some(part) = parts.next() else { break };
        *field = part;
        len += 1;
    }
    (fields, len)
}

fn ll_split_into(output: &mut Vec<String>, value: &str, separator: &str) {
    let mut count = 0;
    for part in ll_split_parts(value, separator) {
        if let Some(slot) = output.get_mut(count) {
            part.clone_into(slot);
        } else {
            output.push(part.to_owned());
        }
        count += 1;
    }
    output.truncate(count);
}

fn ll_strip(value: &str) -> String {
    value.trim().to_owned()
}

fn ll_lower(value: &str) -> String {
    value.to_lowercase()
}

fn ll_starts(value: &str, prefix: &str) -> bool {
    value.starts_with(prefix)
}

fn ll_contains(value: &str, part: &str) -> bool {
    value.contains(part)
}

fn ll_int(value: &str) -> i64 {
    value
        .parse()
        .or_else(|_| value.trim().parse())
        .expect("expected a signed 64-bit integer")
}

fn ll_get(values: &std::collections::HashMap<String, i64>, key: &str, default: i64) -> i64 {
    values.get(key).copied().unwrap_or(default)
}

fn ll_keys(values: &std::collections::HashMap<String, i64>) -> Vec<String> {
    let mut keys: Vec<_> = values.keys().cloned().collect();
    keys.sort_unstable();
    keys
}
