from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
import re

class Formula:
    pass

@dataclass(frozen=True)
class Var(Formula):
    name: str
    def __str__(self) -> str:
        return self.name

@dataclass(frozen=True)
class Not(Formula):
    sub: Formula
    def __str__(self) -> str:
        if isinstance(self.sub, Var):
            return f"¬{self.sub}"
        return f"¬({self.sub})"

@dataclass(frozen=True)
class Binary(Formula):
    left: Formula
    right: Formula
    op: str
    def __str__(self) -> str:
        return f"({self.left} {self.op} {self.right})"

_token_spec = [
    ('SKIP',   r'[ \t\n]+'),
    ('LPAREN', r'\('),
    ('RPAREN', r'\)'),
    ('EQUIV',  r'<->'),
    ('IMPL',   r'->'),
    ('AND',    r'(&|\^)'),
    ('OR',     r'(v|\|)'),
    ('NOT',    r'(~|¬)'),
    ('VAR',    r'[A-Za-z][A-Za-z0-9_]*'),
]

_token_re = re.compile('|'.join(f'(?P<{name}>{pattern})' for name, pattern in _token_spec))

@dataclass
class Token:
    type: str
    value: str

def tokenize(s: str) -> List[Token]:
    pos = 0
    tokens: List[Token] = []
    while pos < len(s):
        m = _token_re.match(s, pos)
        if not m:
            raise SyntaxError(f"Caractere inesperado na posição {pos}: {s[pos]!r}")
        typ = m.lastgroup
        val = m.group(typ)
        if typ != 'SKIP':
            tokens.append(Token(typ, val))
        pos = m.end()
    return tokens

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Optional[Token]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, expected_type: str) -> Token:
        tok = self.peek()
        if tok is None or tok.type != expected_type:
            raise SyntaxError(f"Esperado {expected_type}, encontrado {tok}")
        self.pos += 1
        return tok

    def parse(self) -> Formula:
        result = self.parse_equiv()
        if self.peek() is not None:
            raise SyntaxError(f"Tokens extras após o fim da fórmula: {self.peek()}")
        return result

    def parse_equiv(self) -> Formula:
        left = self.parse_impl()
        while self.peek() and self.peek().type == 'EQUIV':
            self.consume('EQUIV')
            right = self.parse_impl()
            left = Binary(left, right, '<->')
        return left

    def parse_impl(self) -> Formula:
        left = self.parse_or()
        while self.peek() and self.peek().type == 'IMPL':
            self.consume('IMPL')
            right = self.parse_or()
            left = Binary(left, right, '->')
        return left

    def parse_or(self) -> Formula:
        left = self.parse_and()
        while self.peek() and self.peek().type == 'OR':
            self.consume('OR')
            right = self.parse_and()
            left = Binary(left, right, 'v')
        return left

    def parse_and(self) -> Formula:
        left = self.parse_not()
        while self.peek() and self.peek().type == 'AND':
            self.consume('AND')
            right = self.parse_not()
            left = Binary(left, right, '&')
        return left

    def parse_not(self) -> Formula:
        if self.peek() and self.peek().type == 'NOT':
            self.consume('NOT')
            sub = self.parse_not()
            return Not(sub)
        return self.parse_atom()

    def parse_atom(self) -> Formula:
        tok = self.peek()
        if tok is None:
            raise SyntaxError("Fim inesperado da entrada")
        if tok.type == 'VAR':
            self.consume('VAR')
            return Var(tok.value)
        if tok.type == 'LPAREN':
            self.consume('LPAREN')
            inner = self.parse_equiv()
            self.consume('RPAREN')
            return inner
        raise SyntaxError(f"Token inesperado: {tok}")

def parse_formula(s: str) -> Formula:
    tokens = tokenize(s)
    parser = Parser(tokens)
    return parser.parse()

@dataclass(frozen=True)
class SignedFormula:
    sign: str
    formula: Formula
    def __str__(self) -> str:
        return f"{self.sign} {self.formula}"

@dataclass
class Branch:
    formulas: List[SignedFormula] = field(default_factory=list)
    closed: bool = False
    def add(self, sf: SignedFormula) -> None:
        if sf not in self.formulas:
            self.formulas.append(sf)
            for g in self.formulas:
                if g.formula == sf.formula and g.sign != sf.sign:
                    self.closed = True
                    break

@dataclass
class Tableau:
    branches: List[Branch] = field(default_factory=list)
    def is_closed(self) -> bool:
        return all(b.closed for b in self.branches)
    def is_open(self) -> bool:
        return any(not b.closed for b in self.branches)

class TableauProver:
    @staticmethod
    def _is_literal(f: Formula) -> bool:
        return isinstance(f, Var)

    def _step(self, tableau: Tableau) -> bool:
        for bi, branch in enumerate(tableau.branches):
            if branch.closed:
                continue
            for idx, sf in enumerate(branch.formulas):
                if self._is_literal(sf.formula):
                    continue
                s = sf.sign
                f = sf.formula
                if isinstance(f, Not):
                    new_sf = SignedFormula('F' if s == 'T' else 'T', f.sub)
                    new_branch = Branch(formulas=[g for j, g in enumerate(branch.formulas) if j != idx], closed=branch.closed)
                    new_branch.add(new_sf)
                    tableau.branches[bi] = new_branch
                    return True
                if isinstance(f, Binary):
                    op = f.op
                    base_formulas = [g for j, g in enumerate(branch.formulas) if j != idx]
                    if (s == 'T' and op == '&') or (s == 'F' and op == 'v') or (s == 'F' and op == '->'):
                        new_branch = Branch(formulas=list(base_formulas), closed=branch.closed)
                        if s == 'T' and op == '&':
                            new_branch.add(SignedFormula('T', f.left))
                            new_branch.add(SignedFormula('T', f.right))
                        elif s == 'F' and op == 'v':
                            new_branch.add(SignedFormula('F', f.left))
                            new_branch.add(SignedFormula('F', f.right))
                        elif s == 'F' and op == '->':
                            new_branch.add(SignedFormula('T', f.left))
                            new_branch.add(SignedFormula('F', f.right))
                        tableau.branches[bi] = new_branch
                        return True
                    if (s == 'F' and op == '&') or (s == 'T' and op == 'v') or (s == 'T' and op == '->'):
                        b1 = Branch(formulas=list(base_formulas), closed=branch.closed)
                        b2 = Branch(formulas=list(base_formulas), closed=branch.closed)
                        if s == 'F' and op == '&':
                            b1.add(SignedFormula('F', f.left))
                            b2.add(SignedFormula('F', f.right))
                        elif s == 'T' and op == 'v':
                            b1.add(SignedFormula('T', f.left))
                            b2.add(SignedFormula('T', f.right))
                        elif s == 'T' and op == '->':
                            b1.add(SignedFormula('F', f.left))
                            b2.add(SignedFormula('T', f.right))
                        tableau.branches.pop(bi)
                        tableau.branches.insert(bi, b2)
                        tableau.branches.insert(bi, b1)
                        return True
                    if op == '<->':
                        if s == 'T':
                            b1 = Branch(formulas=list(base_formulas), closed=branch.closed)
                            b2 = Branch(formulas=list(base_formulas), closed=branch.closed)
                            b1.add(SignedFormula('T', f.left))
                            b1.add(SignedFormula('T', f.right))
                            b2.add(SignedFormula('F', f.left))
                            b2.add(SignedFormula('F', f.right))
                        else:
                            b1 = Branch(formulas=list(base_formulas), closed=branch.closed)
                            b2 = Branch(formulas=list(base_formulas), closed=branch.closed)
                            b1.add(SignedFormula('T', f.left))
                            b1.add(SignedFormula('F', f.right))
                            b2.add(SignedFormula('F', f.left))
                            b2.add(SignedFormula('T', f.right))
                        tableau.branches.pop(bi)
                        tableau.branches.insert(bi, b2)
                        tableau.branches.insert(bi, b1)
                        return True
        return False

    def expand_tableau(self, tableau: Tableau) -> None:
        while self._step(tableau):
            pass

    def build_tableau_for_validity(self, formula: Formula) -> Tableau:
        neg = Not(formula)
        t = Tableau(branches=[Branch(formulas=[SignedFormula('T', neg)])])
        self.expand_tableau(t)
        return t

    def build_tableau_for_satisfiability(self, formula: Formula) -> Tableau:
        t = Tableau(branches=[Branch(formulas=[SignedFormula('T', formula)])])
        self.expand_tableau(t)
        return t

    def is_valid(self, formula: Formula) -> bool:
        t = self.build_tableau_for_validity(formula)
        return t.is_closed()

    def is_satisfiable(self, formula: Formula) -> bool:
        t = self.build_tableau_for_satisfiability(formula)
        return t.is_open()

    @staticmethod
    def tableau_to_string(tableau: Tableau) -> str:
        lines: List[str] = []
        for i, branch in enumerate(tableau.branches):
            status = "FECHADA" if branch.closed else "ABERTA"
            lines.append(f"Ramificação {i+1} ({status}):")
            for sf in branch.formulas:
                lines.append(f"   {sf}")
        return "\n".join(lines)

def classify_formula(formula: Formula, prover: TableauProver) -> str:
    is_valid = prover.is_valid(formula)
    is_sat = prover.is_satisfiable(formula)
    if is_valid:
        return "VÁLIDA (tautologia)"
    if not is_sat:
        return "INSATISFATÍVEL (contradição)"
    return "CONTINGENTE (satisfatível, mas não válida)"

def main() -> None:
    print("=== Prova de Teoremas por Tableau Analítico (Lógica Proposicional) ===")
    print("Conectivos suportados:")
    print("  Negação:       ~A  ou  ¬A")
    print("  Conjunção:     A & B  ou  A ^ B")
    print("  Disjunção:     A v B  ou  A | B")
    print("  Implicação:    A -> B")
    print("  Equivalência:  A <-> B")
    print("Use variáveis como P, Q, R1, etc. Digite 'sair' para encerrar.\n")

    prover = TableauProver()

    while True:
        try:
            s = input("Digite uma fórmula: ").strip()
        except EOFError:
            break

        if s.lower() in {"sair", "exit", "quit"}:
            break
        if not s:
            continue

        try:
            f = parse_formula(s)
        except SyntaxError as e:
            print(f"Erro de sintaxe: {e}\n")
            continue

        print(f"\nFórmula lida: {f}")
        kind = classify_formula(f, prover)
        print(f"Classificação: {kind}")

        tv = prover.build_tableau_for_validity(f)
        print("\nTableau para teste de VALIDADE (partindo de T ¬φ):")
        print(TableauProver.tableau_to_string(tv))

        ts = prover.build_tableau_for_satisfiability(f)
        print("\nTableau para teste de SATISFATIBILIDADE (partindo de T φ):")
        print(TableauProver.tableau_to_string(ts))
        print("\n" + "=" * 70 + "\n")

if __name__ == "__main__":
    main()