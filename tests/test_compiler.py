import json
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

from llm_compiler import SourceError, compile_source


CLI = Path(__file__).resolve().parents[1] / 'llm'


class CompilerTests(unittest.TestCase):
    def run_program(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'program.llm'
            path.write_text(textwrap.dedent(source), encoding='utf-8')
            return subprocess.run([CLI, 'run', path], input='', text=True, capture_output=True, timeout=30)

    def check_error(self, source, message):
        with self.assertRaisesRegex(SourceError, message):
            compile_source(textwrap.dedent(source))

    def test_ambiguous_branch_and_loop_bindings(self):
        self.check_error('''
            if True:
                value = 1
            print(value)
        ''', 'initialize .* on every path')
        self.check_error('''
            for value in range(1):
                pass
            print(value)
        ''', 'initialize .* on every path')

    def test_unsupported_syntax_is_a_source_error(self):
        self.check_error('import sys', 'Import statements are unsupported')
        self.check_error('print("\\ud800")', 'Unicode scalar values')
        self.check_error('''
            data = {"item": 2}
            data["item"][0] = 1
        ''', 'dictionary entries are int')

    def test_nested_value_semantics_and_chained_temporaries(self):
        result = self.run_program('''
            def add_value(table: list[list[str]]) -> list[list[str]]:
                table[0].append(lower("M"))
                table[0][-1] += "!"
                return table

            if True:
                chosen = "\\\""
            else:
                chosen = "\\\\"
            first = [["A"]]
            second = add_value(first)
            print(chosen + first[0][-1])
            print(second[0][-1])
            print(lower("A") < split("B c", " ")[1] < "d")
            print(-9223372036854775808 // -1)
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '"A\nm!\ntrue\n-9223372036854775808\n')

    def test_line_and_split_loop_snapshots(self):
        result = self.run_program('''
            value = "first\\r\\nsecond\\n"
            separator = ","
            for value in lines(value):
                print(value)
                value += "!"
            print(value)
            source = "a,,b"
            for part in split(source, separator):
                print(part)
                source = "changed"
                separator = "?"
            existing = "keep"
            for existing in lines(""):
                print(existing)
            print(existing)
            for line in lines(lower("TEMPORARY")):
                for token in split(line, " "):
                    print(token)
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'first\nsecond\nsecond!\na\n\nb\nkeep\ntemporary\n')

    def test_empty_split_separator_is_a_runtime_error(self):
        result = self.run_program('''
            for value in split("abc", ""):
                print(value)
        ''')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('split separator cannot be empty', result.stderr)

    def test_read_only_text_loop_values_are_borrowed(self):
        source = '''
            def decorate(value: str) -> str:
                return value + "!"

            saved = ""
            for row in lines("a,é\\r\\n,b"):
                for field in split(row, ","):
                    if field != "":
                        saved = decorate(field)
                        print(saved)
            print(saved)
        '''
        emitted = compile_source(textwrap.dedent(source))
        self.assertNotIn('clone_into(llc_element', emitted)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'a!\né!\nb!\nb!\n')

    def test_single_character_split_uses_a_character_pattern(self):
        source = '''
            for field in split("éaéé", "é"):
                print(field)
            separator = "éé"
            for field in split("éaéé", separator):
                print(field)
        '''
        emitted = compile_source(textwrap.dedent(source))
        self.assertIn(".split('\\u{e9}')", emitted)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '\na\n\n\néa\n\n')

    def test_collection_iteration_borrows_only_without_mutation(self):
        source = '''
            table = [["first"], ["second"]]
            for entry in table:
                print(entry[0])
            nums = [[1], [2]]
            for original in nums:
                nums[1].append(3)
                print(len(original))
            text = "é🙂"
            character = "?"
            for character in text:
                text = "changed"
                print(character)
            print(character)
        '''
        emitted = compile_source(textwrap.dedent(source)).split('fn main()')[1]
        self.assertIn('(v_table).iter()', emitted)
        self.assertIn('(v_nums).clone()', emitted)
        self.assertNotIn('.collect::<Vec<_>>()', emitted)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'first\nsecond\n1\n1\né\n🙂\n🙂\n')

    def test_reused_split_buffers_and_dictionary_keys(self):
        result = self.run_program('''
            source = "a,b"
            fields = split(source, ",")
            snapshot = fields
            fields = split("long", ",")
            print(len(fields))
            print(snapshot[-1])
            fields = split(fields[0], "o")
            print(fields[0])
            counts: dict[str, int] = {}
            key = fields[0]
            counts[key] = 1
            counts[key] += 2
            counts[lower("NG")] = 4
            counts["ng"] += 3
            print(counts[key])
            print(counts[fields[-1]])
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '1\nb\nl\n3\n7\n')

    def test_read_only_split_fields_preserve_short_rows_and_snapshots(self):
        source = '''
            for row in lines("keep::é::\\r\\nskip\\n"):
                fields = split(row, "::")
                if fields[0] == "keep":
                    print(fields[1])
                    print(fields[2])
            data = "old,tail"
            snapshot = split(data, ",")
            data = "new,head"
            print(snapshot[0])
            print(snapshot[-1])
            ascii_fields = split("é,🙂,", ",")
            print(ascii_fields[0])
            print(ascii_fields[1])
            print(ascii_fields[2])
        '''
        emitted = compile_source(textwrap.dedent(source)).split('fn main()')[1]
        self.assertIn('ll_split_fields::<3>', emitted)
        self.assertIn('ll_split_into(&mut v_snapshot', emitted)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'é\n\nold\ntail\né\n🙂\n\n')
        missing = self.run_program('fields = split("a", ",")\nprint(fields[2])')
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn('index 2 out of bounds for length 1', missing.stderr)

    def test_read_only_lines_keep_compact_indexes_and_snapshot_values(self):
        source = '''
            text = "first\\r\\né\\nlast\\r"
            rows = lines(text)
            text = "changed"
            print(len(rows))
            for index in range(len(rows)):
                print(rows[index])
            print(len(rows[-1]))
            count_only = lines("\\n\\r\\n")
            print(len(count_only))
            owned = lines("old\\n")
            owned[0] = "new"
            print(owned[0])
        '''
        emitted = compile_source(textwrap.dedent(source)).split('fn main()')[1]
        self.assertEqual(emitted.count('ll_line_index('), 1)
        self.assertIn('.lines().count()', emitted)
        self.assertIn('v_owned = ll_lines(', emitted)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '3\nfirst\né\nlast\n5\n2\nnew\n')
        missing = self.run_program('rows = lines("")\nprint(rows[-1])')
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn('index -1 out of bounds for length 0', missing.stderr)

    def test_read_only_field_aliases_and_loop_arguments_use_borrowed_slices(self):
        source = '''
            def echo(value: str) -> str:
                print(value)
                return value

            rows = lines("é,🙂")
            fields = split(rows[0], ",")
            item = fields[1]
            print(item)
            for part in split(rows[int(echo("0"))], echo(",")):
                print(part)
        '''
        emitted = compile_source(textwrap.dedent(source)).split('fn main()')[1]
        self.assertIn('ll_split_fields::<2>', emitted)
        self.assertIn('let v_item =', emitted)
        self.assertNotIn('.to_owned()', emitted)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '🙂\n0\n,\né\n🙂\n')

    def test_singleton_list_reuses_capacity_and_evaluates_first(self):
        source = '''
            current = ["a"]
            for index in range(3):
                snapshot = current
                current = [current[0] + "b"]
                current.append(str(index))
                print(snapshot[0])
            print(current[0])
            print(current[1])
        '''
        emitted = compile_source(textwrap.dedent(source)).split('fn main()')[1]
        self.assertIn('v_current.clear();', emitted)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'a\nab\nabb\nabbb\n2\n')

    def test_dictionary_get_add_uses_one_hit_lookup(self):
        source = '''
            def echo(value: int) -> int:
                print(value)
                return value

            counts = {"x": 9223372036854775807}
            key = "x"
            counts[key] = get(counts, key, echo(7)) + echo(1)
            print(counts["x"])
            counts["y"] = get(counts, "y", 3) + 4
            counts["z"] = get(counts, "y", 0) + 1
            print(counts["y"])
            print(counts["z"])
        '''
        emitted = compile_source(textwrap.dedent(source)).split('fn main()')[1]
        self.assertEqual(emitted.count('llc_add_entry('), 2)
        self.assertEqual(emitted.count('ll_get('), 1)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '7\n1\n-9223372036854775808\n7\n8\n')

    def test_integer_parsing_with_or_without_unicode_whitespace(self):
        result = self.run_program('print(int("+42"))\nprint(int(" \\t-7\\u2003"))')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '42\n-7\n')
        invalid = self.run_program('print(int(" 9223372036854775808 "))')
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn('expected a signed 64-bit integer', invalid.stderr)

    def test_lower_can_reuse_temporary_ascii_without_mutating_values(self):
        source = '''
            def temporary(value: str) -> str:
                return value

            named = "MiXeD"
            print(lower(temporary(named)))
            print(lower(temporary("ΟΣ İ")))
            print(lower(named))
            print(named)
        '''
        emitted = compile_source(textwrap.dedent(source)).split('fn main()')[1]
        self.assertEqual(emitted.count('ll_lower_owned('), 2)
        result = self.run_program(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'mixed\nος i\u0307\nmixed\nMiXeD\n')

    def test_string_set_membership_mutation_and_value_semantics(self):
        result = self.run_program('''
            def key() -> str:
                print("key")
                return "é"

            def original() -> set[str]:
                print("set")
                values: set[str] = set()
                values.add("é")
                values.add("é")
                return values

            values = original()
            copied = values
            copied.discard("missing")
            copied.discard("é")
            print(len(values))
            print(len(copied))
            print(key() in original())
            print("é" not in copied)
            print("é" in values == values)
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'set\n1\n0\nkey\nset\ntrue\ntrue\ntrue\n')
        self.check_error('values = set()\nvalues.add(1)', 'expected str, got int')
        self.check_error('values = set()\nprint(1 in values)', 'string.*set')
        custom = self.run_program('def set() -> int:\n    return 5\nprint(set())')
        self.assertEqual(custom.returncode, 0, custom.stderr)
        self.assertEqual(custom.stdout, '5\n')

    def test_cli_outline_can_locate_bodies_with_type_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'program.llm'
            path.write_text('def total(xs: list[int]) -> int:\n    return "wrong"\n\nprint(1)\n', encoding='utf-8')
            result = subprocess.run([CLI, 'outline', path], text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'functions': [dict(
            name='total', parameters=[dict(name='xs', type='list[int]')],
            return_type='int', start_line=1, end_line=2,
        )]})


if __name__ == '__main__':
    unittest.main()
