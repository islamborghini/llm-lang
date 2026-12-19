import json
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "llm"


class CLITest(unittest.TestCase):
    def call(self, *arguments, stdin="", success=True):
        result = subprocess.run(
            arguments, input=stdin, cwd=ROOT, capture_output=True, text=True, timeout=30
        )
        output = result.stdout + result.stderr
        if success:
            self.assertEqual(result.returncode, 0, output)
        else:
            self.assertNotEqual(result.returncode, 0, output)
        return result

    def source(self, text):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trial source.llm"
        path.write_text(textwrap.dedent(text).lstrip(), encoding="utf-8")
        return path

    def test_check_emit_build_and_execute(self):
        source = ROOT / "examples" / "primes.llm"
        self.call(CLI, "check", source)
        self.assertIn("fn main", self.call(CLI, "emit", source).stdout)
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "primes executable"
            self.call(CLI, "build", source, "-o", binary)
            self.assertEqual(self.call(binary).stdout, "2\n3\n5\n7\n11\n13\n17\n19\n")

    def test_runtime_helpers_on_stdin(self):
        source = ROOT / "examples" / "log_counts.llm"
        result = self.call(
            CLI, "run", source,
            stdin="  WARN: disk full\r\ninfo: started\r\nseparator missing\r\nWarn: retrying",
        )
        self.assertEqual(result.stdout, "info 1\nwarn 2\n")

    def test_typed_values_and_control_flow(self):
        source = self.source('''
            def factorial(n: int) -> int:
                if n <= 1:
                    return 1
                else:
                    return n * factorial(n - 1)

            values: list[int] = []
            for i in range(4):
                if i == 1:
                    continue
                if i == 3:
                    break
                values.append(factorial(i))
            values[0] = int(" -7 ")
            total = 0
            for value in values:
                total = total + value
            print(total)
            print(values[-1])
            print(-7 // 3)
            print(7 % -3)
            print(len("é猫"))
            print("é猫"[-1])
            print(starts("é猫", "é"))
        ''')
        result = self.call(CLI, "run", source)
        self.assertEqual(result.stdout, "-5\n2\n-3\n-2\n2\n猫\ntrue\n")

    def test_reports_type_error_as_json(self):
        source = self.source('''
            score = 4
            score = "invalid"
        ''')
        result = self.call(CLI, "check", source, "--json", success=False)
        report = json.loads(result.stdout)
        self.assertFalse(report["ok"])
        diagnostic, = report["diagnostics"]
        self.assertEqual(diagnostic["file"], str(source))
        self.assertEqual((diagnostic["line"], diagnostic["column"]), (2, 9))
        self.assertIn("expected int, got str", diagnostic["message"])


if __name__ == "__main__":
    unittest.main()
