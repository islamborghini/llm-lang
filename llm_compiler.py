"""Check LLM source and lower its typed syntax to Rust."""

import ast
import math
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Type:
    name: str
    item: 'Type | None' = None

    def __str__(self):
        if self.name == 'list':
            return f'list[{self.item}]'
        return self.name

    @property
    def rust(self):
        if self.name == 'list':
            return f'Vec<{self.item.rust}>'
        return {
            'int': 'i64', 'float': 'f64', 'bool': 'bool', 'str': 'String',
            'dict[str, int]': 'std::collections::HashMap<String, i64>',
            'set[str]': 'std::collections::HashSet<String>', 'None': '()',
        }[self.name]

    @property
    def scalar(self):
        return self in (INT, FLOAT, BOOL, STR)

    @property
    def copy(self):
        return self in (INT, FLOAT, BOOL, UNIT)


INT, FLOAT, BOOL, STR, DICT, UNIT = map(Type, ('int', 'float', 'bool', 'str', 'dict[str, int]', 'None'))
SET = Type('set[str]')
SCALARS = {kind.name: kind for kind in (INT, FLOAT, BOOL, STR)}
LIST_STR = Type('list', STR)
BUILTINS = {
    'read': ((), STR), 'lines': ((STR,), LIST_STR), 'split': ((STR, STR), LIST_STR),
    'strip': ((STR,), STR), 'lower': ((STR,), STR), 'starts': ((STR, STR), BOOL),
    'contains': ((STR, STR), BOOL), 'int': ((STR,), INT),
    'get': ((DICT, STR, INT), INT), 'keys': ((DICT,), LIST_STR),
}
RESERVED = {*BUILTINS, 'range', 'print', 'len', 'str', 'float', 'bool', 'dict', 'list'}
COMPARISONS = {
    ast.Eq: '==', ast.NotEq: '!=', ast.Lt: '<', ast.Gt: '>', ast.LtE: '<=', ast.GtE: '>=',
    ast.In: 'in', ast.NotIn: 'not in',
}

# The same index normalization applies to reads, writes and Unicode string indexing.
PRELUDE = '''#![allow(dead_code, unused_mut, unused_variables, unused_assignments, unreachable_code, unused_parens)]

fn llc_floor_div(a: i64, b: i64) -> i64 {
    let quotient = a.wrapping_div(b);
    let remainder = a.wrapping_rem(b);
    if remainder != 0 && (remainder < 0) != (b < 0) { quotient - 1 } else { quotient }
}

fn llc_mod(a: i64, b: i64) -> i64 {
    let remainder = a.wrapping_rem(b);
    if remainder != 0 && (remainder < 0) != (b < 0) { remainder + b } else { remainder }
}

fn llc_index(index: i64, len: usize) -> usize {
    let offset = if index < 0 { index + len as i64 } else { index };
    assert!(offset >= 0 && (offset as usize) < len, "index {index} out of bounds for length {len}");
    offset as usize
}

fn llc_at<T>(list: &[T], index: i64) -> &T {
    &list[llc_index(index, list.len())]
}

fn llc_at_mut<T>(list: &mut [T], index: i64) -> &mut T {
    &mut list[llc_index(index, list.len())]
}

fn llc_char(text: &str, index: i64) -> String {
    let character = if index < 0 {
        text.chars().rev().nth((-(index + 1)) as usize)
    } else {
        text.chars().nth(index as usize)
    };
    character.unwrap_or_else(|| panic!("string index {index} out of bounds")).into()
}

fn llc_set(map: &mut std::collections::HashMap<String, i64>, key: std::borrow::Cow<'_, str>, value: i64) {
    if let Some(entry) = map.get_mut(key.as_ref()) {
        *entry = value;
    } else {
        map.insert(key.into_owned(), value);
    }
}

fn llc_add_entry(map: &mut std::collections::HashMap<String, i64>, key: &str, default: i64, delta: i64) {
    if let Some(entry) = map.get_mut(key) {
        *entry = entry.wrapping_add(delta);
    } else {
        map.insert(key.to_owned(), default.wrapping_add(delta));
    }
}
'''


class SourceError(Exception):
    def __init__(self, message, line, column):
        super().__init__(message)
        self.line = line
        self.column = column


@dataclass(frozen=True)
class Expr:
    kind: Type
    code: str
    place: bool = False
    string_literal: str | None = None
    text_slice: bool = False

    def owned(self):
        if self.text_slice:
            return f'({self.code}).to_owned()'
        if self.place and not self.kind.copy:
            return f'({self.code}).clone()'
        return self.code

    def borrowed(self):
        if self.kind == STR:
            if self.text_slice:
                return f'({self.code})'
            return self.string_literal or f'({self.code}).as_str()'
        return f'&({self.code})'


def rust_name(prefix, name):
    if name.isascii():
        return f'{prefix}_{name}'
    return f'{prefix}u_{name.encode().hex()}'


def rust_string(value):
    escapes = {'\\': '\\\\', '"': '\\"', '\n': '\\n', '\r': '\\r', '\t': '\\t'}
    return '"' + ''.join(escapes.get(char, char if char.isprintable() else f'\\u{{{ord(char):x}}}')
                         for char in value) + '"'


class Compiler:
    def __init__(self, source):
        self.source = source
        self.lines = source.split('\n')
        self.functions = {}

    def error(self, node, message):
        line = node.lineno
        prefix = self.lines[line - 1].encode('utf-8')[:node.col_offset]
        raise SourceError(message, line, len(prefix.decode('utf-8')) + 1)

    def annotation(self, node):
        if isinstance(node, ast.Name) and node.id in SCALARS:
            return SCALARS[node.id]
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            if node.value.id == 'list':
                return Type('list', self.annotation(node.slice))
            if node.value.id == 'dict' and isinstance(node.slice, ast.Tuple):
                if [part.id if isinstance(part, ast.Name) else '' for part in node.slice.elts] == ['str', 'int']:
                    return DICT
            if node.value.id == 'set' and isinstance(node.slice, ast.Name) and node.slice.id == 'str':
                return SET
        self.error(node, 'use int, float, bool, str, list[T], dict[str, int], or set[str] as a type')

    def parse(self):
        try:
            module = ast.parse(self.source)
        except SyntaxError as error:
            raise SourceError(error.msg, error.lineno or 1, max(1, error.offset or 1)) from None

        main = []
        for node in module.body:
            if not isinstance(node, ast.FunctionDef):
                main.append(node)
                continue
            if node.name in self.functions or node.name in RESERVED:
                self.error(node, f'choose a new function name; {node.name!r} is already defined')
            args = node.args
            if (node.decorator_list or getattr(node, 'type_params', ()) or args.posonlyargs or args.kwonlyargs
                    or args.vararg or args.kwarg or args.defaults):
                self.error(node, 'use a plain def with typed positional parameters and no defaults')
            params = {}
            for arg in args.args:
                if arg.annotation is None:
                    self.error(arg, f'add a type to parameter {arg.arg!r}')
                if arg.arg in params:
                    self.error(arg, f'parameter {arg.arg!r} is already defined')
                params[arg.arg] = self.annotation(arg.annotation)
            unit = isinstance(node.returns, ast.Constant) and node.returns.value is None
            result = UNIT if node.returns is None or unit else self.annotation(node.returns)
            self.functions[node.name] = node, params, result
        return main

    def compile(self):
        main = self.parse()
        functions = [Body(self, result, params).compile(rust_name('f', name), node.body, node)
                     for name, (node, params, result) in self.functions.items()]
        functions.append(Body(self, None, {}).compile('main', main))
        return '\n\n'.join(functions) + '\n'


class Body:
    def __init__(self, compiler, result, params):
        self.compiler = compiler
        self.error = compiler.error
        self.result = result
        self.params = params
        self.locals = params.copy()
        self.initialized = set(params)
        self.text_slices = set()
        self.slice_uses = set()
        self.iter_refs = set()
        self.list_buffers = set()
        self.split_indexes = set()
        self.line_indexes = set()
        self.line_counts = set()
        self.loop_depth = 0

    def compile(self, name, statements, function=None):
        self.parents = {}
        self.name_uses = defaultdict(set)
        for statement in statements:
            for node in ast.walk(statement):
                self.parents.update((child, node) for child in ast.iter_child_nodes(node))
                if isinstance(node, ast.Name):
                    self.name_uses[node.id].add(node)
        body, falls_through = self.block(statements)
        if falls_through and self.result not in (None, UNIT):
            self.error(function, f'add a return of type {self.result} on every path through {function.name!r}')
        params = ', '.join(f'mut {rust_name("v", key)}: {kind.rust}' for key, kind in self.params.items())
        result = '' if self.result in (None, UNIT) else f' -> {self.result.rust}'
        declarations = []
        for key, kind in self.locals.items():
            if key not in self.params:
                initializer = ' = Vec::new()' if key in self.list_buffers else ''
                declarations.append(f'let mut {rust_name("v", key)}: {kind.rust}{initializer};')
        return self.braces(f'fn {name}({params}){result}', declarations + body)

    @staticmethod
    def braces(header, lines):
        inner = '\n'.join('    ' + line for statement in lines for line in statement.split('\n'))
        return header + ' {\n' + inner + '\n}'

    def block(self, statements):
        lines = []
        falls_through = True
        for index, statement in enumerate(statements):
            code, continues = self.statement(statement, statements, index)
            # A trailing statement can make Rust infer an implicit unit return.
            if falls_through:
                lines.extend(code)
            falls_through = falls_through and continues
        return lines, falls_through

    def bind(self, node, kind):
        previous = self.locals.get(node.id)
        if previous is not None and previous != kind:
            self.error(node, f'{node.id!r} has type {previous}; assign a value of that type')
        self.locals[node.id] = kind
        self.initialized.add(node.id)
        return rust_name('v', node.id)

    def name(self, node):
        if node.id not in self.initialized:
            if node.id in self.locals:
                self.error(node, f'initialize {node.id!r} on every path before reading it')
            self.error(node, f'define {node.id!r} before reading it')
        binding = rust_name('v', node.id)
        if node.id in self.iter_refs:
            binding = f'*{binding}'
        return Expr(self.locals[node.id], binding, True,
                    text_slice=node.id in self.text_slices or node in self.slice_uses)

    def statement(self, node, statements, index):
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                self.error(node, 'assign to one target per statement')
            return self.assign(node.targets[0], node.value, statements, index), True
        if isinstance(node, ast.AnnAssign):
            if not isinstance(node.target, ast.Name) or node.value is None:
                self.error(node, 'give a named variable an initial value with its annotation')
            kind = self.compiler.annotation(node.annotation)
            return self.assign(node.target, node.value, statements, index, kind), True
        if isinstance(node, ast.AugAssign):
            if isinstance(node.target, ast.Name):
                existing = self.name(node.target)
                value = self.binary(node, node.op, existing, self.expr(node.value))
                return [f'{existing.code} = {value.owned()};'], True
            return self.write(node.target, node.value, node.op), True
        if isinstance(node, ast.Expr):
            value = self.expr(node.value)
            return [f'let _ = {value.borrowed() if value.place else value.code};'], True
        if isinstance(node, ast.Pass):
            return [], True
        if isinstance(node, ast.If):
            condition = self.expr(node.test, BOOL)
            before = self.initialized.copy()
            yes, yes_falls = self.block(node.body)
            yes_init = self.initialized
            self.initialized = before
            no, no_falls = self.block(node.orelse)
            if yes_falls and no_falls:
                self.initialized &= yes_init
            elif yes_falls:
                self.initialized = yes_init
            code = self.braces(f'if {condition.code}', yes)
            if node.orelse:
                code += self.braces(' else', no)
            return [code], yes_falls or no_falls
        if isinstance(node, (ast.While, ast.For)):
            return [self.loop(node)], True
        if isinstance(node, (ast.Break, ast.Continue)):
            keyword = type(node).__name__.lower()
            if not self.loop_depth:
                self.error(node, f'use {keyword} inside a loop')
            return [f'{keyword};'], False
        if isinstance(node, ast.Return):
            if self.result is None:
                self.error(node, 'use return inside a function')
            empty = node.value is None or isinstance(node.value, ast.Constant) and node.value.value is None
            if empty:
                if self.result != UNIT:
                    self.error(node, f'return a value of type {self.result}')
                return ['return;'], False
            return [f'return {self.expr(node.value, self.result).owned()};'], False
        self.error(node, f'{type(node).__name__} statements are unsupported; use assignments, calls, or control flow')

    def loop(self, node):
        if node.orelse:
            self.error(node, 'remove the else block from this loop')
        before = self.initialized.copy()
        prefix = []
        setup = []
        target_scope = None
        text_elements = False
        if isinstance(node, ast.While):
            header = f'while {self.expr(node.test, BOOL).code}'
        else:
            if not isinstance(node.target, ast.Name):
                self.error(node.target, 'use a single variable as a loop target')
            expr = node.iter
            target = node.target.id
            written = self.loop_writes(node.body)
            local_target = target not in before and target not in written
            written.add(target)
            stable_source = isinstance(expr, ast.Name) and expr.id not in written
            call = expr.func.id if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) else None
            if call == 'range':
                if expr.keywords or len(expr.args) not in (1, 2):
                    self.error(expr, 'use range(stop) or range(start, stop) with int bounds')
                bounds = [f'({self.expr(arg, INT).code})' for arg in expr.args]
                if len(bounds) == 1:
                    bounds.insert(0, '0_i64')
                kind, iterator = INT, '..'.join(bounds)
            elif call in ('lines', 'split'):
                setup, iterator = self.text_iterator(node, call, written)
                text_elements = True
                kind = STR
            else:
                value = self.expr(expr)
                if value.kind.name == 'list':
                    kind, iterator = value.kind.item, value.owned()
                    if stable_source:
                        iterator = f'({value.code}).iter()'
                        if local_target and not kind.copy:
                            target_scope = self.iter_refs
                        else:
                            iterator += '.copied()' if kind.copy else '.cloned()'
                elif value.kind == DICT:
                    kind, iterator = STR, f'll_keys({value.borrowed()})'
                elif value.kind == STR:
                    kind = STR
                    text = value.borrowed()
                    if not (stable_source or value.string_literal):
                        setup.append(f'let llc_text = {value.owned()};')
                        text = 'llc_text.as_str()'
                    iterator = f'll_char_slices({text})'
                    text_elements = True
                else:
                    self.error(expr, 'iterate over a list, dict, str, or range')
            binding = self.bind(node.target, kind)
            header = f'for llc_element in {iterator}'
            if text_elements and local_target:
                target_scope = self.text_slices
            if target_scope is not None:
                target_scope.add(target)
                prefix = [f'let {binding} = llc_element;']
            elif text_elements:
                if target not in before:
                    setup.append(f'{binding} = String::new();')
                prefix = [f'std::borrow::ToOwned::clone_into(llc_element, &mut {binding});']
            else:
                prefix = [f'{binding} = llc_element;']
        self.loop_depth += 1
        body, _ = self.block(node.body)
        self.loop_depth -= 1
        if target_scope is not None:
            target_scope.remove(target)
        self.initialized = before
        code = self.braces(header, prefix + body)
        return self.braces('', [*setup, code]).lstrip() if setup else code

    @staticmethod
    def loop_writes(statements):
        written = set()
        for statement in statements:
            for node in ast.walk(statement):
                if isinstance(node, (ast.Name, ast.Subscript)) and isinstance(node.ctx, ast.Store):
                    root = node
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    root = node.func.value
                else:
                    continue
                while isinstance(root, ast.Subscript):
                    root = root.value
                if isinstance(root, ast.Name):
                    written.add(root.id)
        return written

    def text_iterator(self, loop, name, written):
        call = loop.iter
        if call.keywords:
            self.error(call, 'pass arguments by position')
        self.arity(call, name, len(BUILTINS[name][0]))
        setup = []
        arguments = []
        for index, argument in enumerate(call.args):
            value = self.expr(argument, STR)
            # Borrow only bindings that cannot be reassigned while this iterator lives.
            if value.string_literal or isinstance(argument, ast.Name) and argument.id not in written:
                arguments.append(value.borrowed())
            elif value.text_slice:
                temporary = f'llc_text_{index}'
                setup.append(f'let {temporary} = {value.borrowed()};')
                arguments.append(temporary)
            else:
                temporary = f'llc_text_{index}'
                setup.append(f'let {temporary} = {value.owned()};')
                arguments.append(f'{temporary}.as_str()')
        if name == 'lines':
            return setup, f'{arguments[0]}.lines()'
        return setup, self.split_iterator(*arguments, call.args[1])

    @staticmethod
    def split_iterator(text, separator, separator_node):
        if isinstance(separator_node, ast.Constant) and isinstance(separator_node.value, str):
            if len(separator_node.value) == 1:
                return f"{text}.split('\\u{{{ord(separator_node.value):x}}}')"
        return f'll_split_parts({text}, {separator})'

    def assign(self, target, node, statements, index, declared=None):
        if isinstance(target, ast.Name):
            expected = declared or self.locals.get(target.id)
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'lines'
                    and len(node.args) == 1 and not node.keywords and expected in (None, LIST_STR)):
                projected = self.line_projection(target, node.args[0], statements[index + 1:])
                if projected is not None:
                    return projected
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'split'
                    and len(node.args) == 2 and not node.keywords and expected in (None, LIST_STR)
                    and not any(isinstance(use, ast.Name) and use.id == target.id
                                for arg in node.args for use in ast.walk(arg))):
                values = [self.expr(arg, STR) for arg in node.args]
                text, separator = (value.borrowed() for value in values)
                binding = self.bind(target, LIST_STR)
                field_count = self.split_projection(target, node, values, statements[index + 1:])
                if field_count:
                    literal = node.args[1]
                    if (isinstance(literal, ast.Constant) and isinstance(literal.value, str)
                            and len(literal.value) == 1 and literal.value.isascii()):
                        iterator = f'll_split_ascii({text}, {ord(literal.value)})'
                    else:
                        iterator = self.split_iterator(text, separator, literal)
                    return [f'let {binding} = ll_split_fields::<{field_count}>({iterator});']
                self.list_buffers.add(target.id)
                return [f'll_split_into(&mut {binding}, {text}, {separator});']
            if (self.loop_depth and isinstance(node, ast.List) and len(node.elts) == 1
                    and (expected is None or expected.name == 'list')):
                item = self.expr(node.elts[0], expected.item if expected else None)
                if item.kind == UNIT:
                    self.error(node.elts[0], 'list elements must produce values')
                binding = self.bind(target, Type('list', item.kind))
                self.list_buffers.add(target.id)
                return [f'{{ let llc_item = {item.owned()}; {binding}.clear(); {binding}.push(llc_item); }}']
            value = self.expr(node, expected)
            if value.kind == UNIT:
                self.error(node, 'assign an expression that produces a value')
            binding = self.bind(target, value.kind)
            if value.text_slice:
                uses, _ = self.local_uses(target, statements[index + 1:])
                if uses and all(isinstance(use.ctx, ast.Load) for use in uses):
                    self.slice_uses.update(uses)
                    return [f'let {binding} = {value.borrowed()};']
            return [f'{binding} = {value.owned()};']
        return self.write(target, node)

    def local_uses(self, target, following):
        uses = self.name_uses[target.id] - {target}
        if not uses:
            return set(), set()
        scope = {use for statement in following for use in ast.walk(statement) if isinstance(use, ast.Name)}
        return (uses, scope) if uses <= scope else (set(), scope)

    def line_projection(self, target, argument, following):
        indexes, lengths = [], []
        uses, scope = self.local_uses(target, following)
        if not uses:
            return None
        for use in uses:
            parent = self.parents[use]
            if isinstance(parent, ast.Subscript) and parent.value is use and isinstance(parent.ctx, ast.Load):
                indexes.append(parent)
            elif (isinstance(parent, ast.Call) and isinstance(parent.func, ast.Name)
                  and parent.func.id == 'len' and parent.args == [use] and not parent.keywords):
                lengths.append(parent)
            else:
                return None
        value = self.expr(argument, STR)
        binding = self.bind(target, LIST_STR)
        if not indexes:
            self.line_counts.update(lengths)
            return [f'let {binding} = ({value.borrowed()}.lines().count() as i64);']
        self.line_indexes.update(indexes)
        stable = isinstance(argument, ast.Name) and not any(
            use.id == argument.id and isinstance(use.ctx, ast.Store) for use in scope
        )
        if stable or value.string_literal:
            return [f'let {binding} = ll_line_index({value.borrowed()});']
        text = f'llc_text_{binding}'
        return [f'let {text} = {value.owned()};', f'let {binding} = ll_line_index({text}.as_str());']

    def split_projection(self, target, call, values, following):
        if any(not value.text_slice and not isinstance(arg, (ast.Name, ast.Constant))
               for arg, value in zip(call.args, values)):
            return 0
        uses, scope = self.local_uses(target, following)
        if not uses:
            return 0
        indexes = []
        for use in uses:
            index = self.parents[use]
            # shortcut: keep at most 16 fields on the stack, use the owned list beyond that.
            if not (isinstance(index, ast.Subscript) and index.value is use
                    and isinstance(index.ctx, ast.Load) and isinstance(index.slice, ast.Constant)
                    and type(index.slice.value) is int and 0 <= index.slice.value < 16):
                return 0
            indexes.append(index)
        arguments = {argument.id for argument in call.args if isinstance(argument, ast.Name)}
        if any(use.id in arguments and isinstance(use.ctx, ast.Store) for use in scope):
            return 0
        self.split_indexes.update(indexes)
        return max(index.slice.value for index in indexes) + 1

    def write(self, target, node, operator=None):
        setup, existing, mutable, key = self.address(target)
        if operator is None:
            if key and isinstance(target.value, ast.Name):
                fused = self.get_add(target, node, mutable)
                if fused is not None:
                    return [fused]
            value = self.expr(node, existing.kind)
            lines = [f'let llc_value = {value.owned()};', *setup]
        else:
            value = self.binary(target, operator, existing, self.expr(node))
            lines = [*setup, f'let llc_value = {value.owned()};']
        lines.append(f'llc_set(&mut ({mutable}), {key}, llc_value);' if key else f'({mutable}) = llc_value;')
        return ['{ ' + ' '.join(lines) + ' }']

    def get_add(self, target, node, mutable):
        match node:
            case ast.BinOp(
                left=ast.Call(func=ast.Name(id='get'), args=[ast.Name(id=source), key, default], keywords=[]),
                op=ast.Add(), right=delta,
            ):
                if (source == target.value.id and isinstance(key, (ast.Name, ast.Constant))
                        and ast.dump(key) == ast.dump(target.slice)):
                    key = self.expr(key, STR).borrowed()
                    default = self.expr(default, INT).code
                    delta = self.expr(delta, INT).code
                    return (f'{{ let llc_default = {default}; let llc_delta = {delta}; '
                            f'llc_add_entry(&mut {mutable}, {key}, llc_default, llc_delta); }}')
        return None

    def address(self, target):
        """Compute each index once, giving both a read and a mutation of that location."""
        indexes = []
        root = target
        while isinstance(root, ast.Subscript):
            indexes.append(root)
            root = root.value
        if not isinstance(root, ast.Name):
            self.error(target, 'mutate a named list or dictionary, or an element nested in a named list')
        current = self.name(root)
        mutable = current.code
        setup = []
        for offset, indexed in enumerate(reversed(indexes)):
            key = f'llc_key_{offset}'
            if current.kind == DICT:
                if offset + 1 != len(indexes):
                    self.error(indexed, 'dictionary entries are int and cannot be indexed again')
                item = self.expr(indexed.slice, STR)
                parts = item.borrowed() if isinstance(indexed.slice, ast.Name) or item.string_literal else item.owned()
                setup.append(f'let {key} = std::borrow::Cow::from({parts});')
                return setup, Expr(INT, f'({current.code})[{key}.as_ref()]', True), mutable, key
            if current.kind.name != 'list':
                self.error(indexed, 'assign through an index of a list or dictionary')
            item = self.expr(indexed.slice, INT)
            setup.append(f'let {key} = {item.code};')
            current = Expr(current.kind.item, f'*llc_at(&({current.code}), {key})', True)
            mutable = f'*llc_at_mut(&mut ({mutable}), {key})'
        return setup, current, mutable, None

    def expr(self, node, expected=None):
        result = self.expression(node, expected)
        if expected is not None and result.kind != expected:
            self.error(node, f'expected {expected}, got {result.kind}')
        return result

    def expression(self, node, expected):
        if isinstance(node, ast.Constant):
            value = node.value
            if type(value) is bool:
                return Expr(BOOL, str(value).lower())
            if type(value) is int:
                if not -(2**63) <= value < 2**63:
                    self.error(node, 'use an integer that fits in signed 64 bits')
                return Expr(INT, f'{value}_i64')
            if type(value) is float:
                if not math.isfinite(value):
                    self.error(node, 'use a finite 64-bit float literal')
                return Expr(FLOAT, f'{value!r}_f64')
            if type(value) is str:
                if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
                    self.error(node, 'use Unicode scalar values in string literals')
                literal = rust_string(value)
                return Expr(STR, f'String::from({literal})', string_literal=literal)
        if isinstance(node, ast.Name):
            return self.name(node)
        if isinstance(node, ast.List):
            item = expected.item if expected is not None else None
            values = []
            for element in node.elts:
                value = self.expr(element, item)
                item = value.kind
                if item == UNIT:
                    self.error(element, 'list elements must produce values')
                values.append(value.owned())
            if item is None:
                self.error(node, 'give an empty list a type, such as items: list[int] = []')
            return Expr(Type('list', item), f'vec![{", ".join(values)}]')
        if isinstance(node, ast.Dict):
            pairs = []
            for key, value in zip(node.keys, node.values):
                if key is None:
                    self.error(node, 'write dictionary entries as string keys and integer values')
                pairs.append(f'({self.expr(key, STR).owned()}, {self.expr(value, INT).code})')
            entries = f'from([{", ".join(pairs)}])' if pairs else 'new()'
            return Expr(DICT, f'std::collections::HashMap::{entries}')
        if isinstance(node, ast.BinOp):
            return self.binary(node, node.op, self.expr(node.left), self.expr(node.right))
        if isinstance(node, ast.UnaryOp):
            if (isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
                    and type(node.operand.value) is int and node.operand.value == 2**63):
                return Expr(INT, 'i64::MIN')
            if isinstance(node.op, ast.Not):
                return Expr(BOOL, f'(!({self.expr(node.operand, BOOL).code}))')
            value = self.expr(node.operand)
            if value.kind in (INT, FLOAT):
                if isinstance(node.op, ast.UAdd):
                    return value
                if isinstance(node.op, ast.USub):
                    code = f'({value.code}).wrapping_neg()' if value.kind == INT else f'(-({value.code}))'
                    return Expr(value.kind, code)
            self.error(node, 'use not with bool or unary + or - with a number')
        if isinstance(node, ast.BoolOp):
            operator = ' && ' if isinstance(node.op, ast.And) else ' || '
            return Expr(BOOL, '(' + operator.join(f'({self.expr(value, BOOL).code})' for value in node.values) + ')')
        if isinstance(node, ast.Compare):
            return self.compare(node)
        if isinstance(node, ast.Subscript):
            value = self.expr(node.value)
            if node in self.line_indexes:
                index = self.expr(node.slice, INT).code
                return Expr(STR, f'{value.code}.at({index})', True, text_slice=True)
            if node in self.split_indexes:
                index = self.expr(node.slice, INT).code
                fields = value.code
                return Expr(STR, f'*llc_at(&{fields}.0[..{fields}.1], {index})', True, text_slice=True)
            if value.kind == DICT:
                key = self.expr(node.slice, STR)
                return Expr(INT, f'({value.code})[{key.borrowed()}]', True)
            if value.kind == STR:
                return Expr(STR, f'llc_char({value.borrowed()}, {self.expr(node.slice, INT).code})')
            if value.kind.name == 'list':
                return Expr(value.kind.item, f'*llc_at({value.borrowed()}, {self.expr(node.slice, INT).code})', True)
            self.error(node, 'index a list, str, or dict')
        if isinstance(node, ast.Call):
            return self.call(node)
        self.error(node, f'{type(node).__name__} expressions are unsupported here; use a typed value or named call')

    def binary(self, node, operator, left, right):
        kind = left.kind
        if kind != right.kind:
            self.error(node, f'operands must have the same type, got {kind} and {right.kind}')
        if isinstance(operator, ast.Add) and kind == STR:
            return Expr(STR, f'({left.owned()} + {right.borrowed()})')
        if kind in (INT, FLOAT):
            arithmetic = {ast.Add: ('+', 'wrapping_add'), ast.Sub: ('-', 'wrapping_sub'),
                          ast.Mult: ('*', 'wrapping_mul')}
            op = type(operator)
            if op in arithmetic:
                symbol, method = arithmetic[op]
                if kind == INT:
                    return Expr(INT, f'({left.code}).{method}({right.code})')
                return Expr(FLOAT, f'(({left.code}) {symbol} ({right.code}))')
            if op is ast.Div and kind == FLOAT:
                return Expr(FLOAT, f'(({left.code}) / ({right.code}))')
            if kind == INT and op in (ast.FloorDiv, ast.Mod):
                helper = 'llc_floor_div' if op is ast.FloorDiv else 'llc_mod'
                return Expr(INT, f'{helper}({left.code}, {right.code})')
        self.error(node, 'use +, -, * with numbers, / with float, // or % with int, or + with str')

    def compare(self, node):
        values = [self.expr(part) for part in [node.left, *node.comparators]]
        symbols = []
        for operator, left, right in zip(node.ops, values, values[1:]):
            symbol = COMPARISONS.get(type(operator))
            if symbol is None:
                self.error(node, 'use ==, !=, <, <=, >, >=, in, or not in to compare values')
            if symbol in ('in', 'not in'):
                if left.kind != STR or right.kind != SET:
                    self.error(node, 'test a string for membership in a set[str]')
            elif left.kind != right.kind or left.kind == UNIT:
                self.error(node, f'compare non-unit values of the same type, got {left.kind} and {right.kind}')
            elif symbol not in ('==', '!=') and left.kind not in (INT, FLOAT, STR):
                self.error(node, f'use == or != to compare {left.kind} values')
            symbols.append(symbol)
        if len(symbols) == 1:
            return Expr(BOOL, self.compare_values(symbols[0], values[0].borrowed(), values[1].borrowed()))
        # Keep each operand alive in its own block and evaluate later operands lazily.
        code = ''
        for index in reversed(range(1, len(values))):
            compare = self.compare_values(symbols[index - 1], f'&llc_compare_{index - 1}', f'&llc_compare_{index}')
            code = ('{ ' + f'let llc_compare_{index} = {values[index].owned()}; {compare}'
                    + (f' && {code}' if code else '') + ' }')
        return Expr(BOOL, '{ ' + f'let llc_compare_0 = {values[0].owned()}; {code}' + ' }')

    @staticmethod
    def compare_values(symbol, left, right):
        if symbol in ('in', 'not in'):
            negation = '!' if symbol == 'not in' else ''
            return f'({negation}ll_set_contains({left}, {right}))'
        return f'({left} {symbol} {right})'

    def call(self, node):
        if node.keywords:
            self.error(node, 'pass arguments by position')
        if isinstance(node.func, ast.Attribute) and node.func.attr in ('append', 'add', 'discard'):
            method = node.func.attr
            self.arity(node, method, 1)
            setup, value, receiver, _ = self.address(node.func.value)
            if method == 'append':
                if value.kind.name != 'list':
                    self.error(node.func, 'call append on a list')
                expected, operation = value.kind.item, 'push'
            else:
                if value.kind != SET:
                    self.error(node.func, f'call {method} on a set[str]')
                expected, operation = STR, 'insert' if method == 'add' else 'remove'
            item = self.expr(node.args[0], expected)
            if method == 'discard' and (isinstance(node.args[0], ast.Name) or item.string_literal):
                setup.append(f'let llc_item = {item.borrowed()};')
                argument = 'llc_item'
            else:
                setup.append(f'let llc_item = {item.owned()};')
                argument = 'llc_item.as_str()' if method == 'discard' else 'llc_item'
            code = ' '.join([*setup, f'({receiver}).{operation}({argument});'])
            return Expr(UNIT, '{ ' + code + ' }')
        if not isinstance(node.func, ast.Name):
            self.error(node.func, 'call a named function, list append, or set add or discard')
        name = node.func.id
        if name in BUILTINS:
            params, result = BUILTINS[name]
            self.arity(node, name, len(params))
            args = [self.expr(arg, kind) for arg, kind in zip(node.args, params)]
            if name == 'lower' and not (args[0].place or args[0].string_literal):
                return Expr(STR, f'll_lower_owned({args[0].owned()})')
            return Expr(result, f'll_{name}({", ".join(arg.borrowed() if not arg.kind.copy else arg.code for arg in args)})')
        if name in ('len', 'print', 'str'):
            self.arity(node, name, 1)
            value = self.expr(node.args[0])
            if name == 'len':
                if node in self.line_counts:
                    return Expr(INT, value.code)
                if value.kind == STR:
                    return Expr(INT, f'({value.borrowed()}.chars().count() as i64)')
                if value.kind in (DICT, SET) or value.kind.name == 'list':
                    return Expr(INT, f'(({value.code}).len() as i64)')
                self.error(node.args[0], 'measure the length of a str, list, dict, or set')
            if not value.kind.scalar:
                self.error(node.args[0], f'pass a scalar int, float, bool, or str to {name}')
            if name == 'print':
                return Expr(UNIT, f'println!("{{}}", {value.borrowed()})')
            return value if value.kind == STR else Expr(STR, f'({value.code}).to_string()')
        if name == 'range':
            self.error(node, 'use range directly in a for loop')
        if name in self.compiler.functions:
            _, params, result = self.compiler.functions[name]
            self.arity(node, name, len(params))
            args = [self.expr(arg, kind).owned() for arg, kind in zip(node.args, params.values())]
            return Expr(result, f'{rust_name("f", name)}({", ".join(args)})')
        if name == 'set':
            self.arity(node, name, 0)
            return Expr(SET, 'std::collections::HashSet::new()')
        self.error(node.func, f'define function {name!r} with def or use a built-in')

    def arity(self, node, name, count):
        if len(node.args) != count:
            self.error(node, f'{name} expects {count} argument{"s" if count != 1 else ""}')


def compile_source(source):
    return PRELUDE + '\n' + Compiler(source).compile()


def outline_source(source):
    compiler = Compiler(source)
    compiler.parse()
    return {'functions': [
        dict(name=name, parameters=[dict(name=key, type=str(kind)) for key, kind in params.items()],
             return_type=str(result), start_line=node.lineno, end_line=node.end_lineno)
        for name, (node, params, result) in compiler.functions.items()
    ]}
