# Final held-out task prompts

Programs read valid UTF-8 stdin with LF line endings and an optional final newline. There are no carriage returns. Print one base-10 integer per line. All integers and intermediate results fit signed 64-bit. Use standard-library facilities. Each follow-up preserves the initial outputs and adds one line.

## `production_plan`

The first line gives a nonnegative cost to switch production lines. Each subsequent line gives the nonnegative cost of making the next batch on line A and on line B, separated by one space. Make every batch in input order. The initial choice of line has no switching cost. Print the minimum total cost. With no batches, print zero.

Follow-up. Among plans that attain the minimum total cost, append the fewest switches.

## `parcel_prefix`

The first line gives a nonnegative number of parcel routing rules. Each of the next lines up to this count contains a nonempty digit prefix and a nonnegative fee, separated by one space. Rule prefixes are distinct. Each remaining line is a shipment address, a nonempty digit string. Leading zeros are significant. Apply the fee of the longest matching rule prefix and count the address as matched. For an unmatched address, the fee is zero. Print the total fees and the number of matched addresses. All prefixes and addresses consist of one to twelve ASCII digits.

Follow-up. Append the number of addresses equal to a full rule prefix.

## `template_expansion`

The first line gives a nonnegative number of variable definitions. Each of the next lines up to this count contains a distinct nonempty ASCII identifier followed by a space and a UTF-8 value. The space separator always appears. Values may be empty or contain spaces. Each remaining line is a template. In a template, a variable reference is `|name|`. All delimiters occur in pairs around valid identifiers. Other characters are literal. Variable names are case-sensitive. Defined variables expand to their value without further expansion. Undefined references expand to the empty string. Print the total number of Unicode code points after expansion across all template lines, excluding line breaks. Then print the number of undefined references, counting occurrences.

Follow-up. Append the number of expanded template lines whose length exceeds 80 Unicode code points.

## `sparse_rank`

The first line contains a positive feature count and a signed cutoff, separated by one space. The next line lists the signed feature weights. Each subsequent line gives one candidate's nonempty sparse feature vector as space-separated pairs of feature index and signed value. Indexing starts at zero and a candidate lists each index at most once. A candidate's score is the dot product of its feature vector and the weights, with missing features treated as zero. Print how many candidates score at or above the cutoff, and the greatest candidate score. If there are no candidates, both outputs are zero.

Follow-up. Append the number of candidates tied for the greatest score.
