import ply.lex as lex
import ply.yacc as yacc
import hashlib
import json

tokens = (
    'BLOCK', 'ADD', 'PRINT', 'MINE', 'EXPORT', 'RUN',
    'ID', 'STRING', 'NUMBER',
    'LBRACE', 'RBRACE', 'COMMA', 'COLON', 'PROOF'
)

t_LBRACE = r'\{'
t_RBRACE = r'\}'
t_COMMA = r','
t_COLON = r':'
t_ignore = ' \t\n'


def t_BLOCK(t):
    r'block'
    return t


def t_ADD(t):
    r'add'
    return t


def t_PRINT(t):
    r'print'
    return t


def t_MINE(t):
    r'mine'
    return t


def t_EXPORT(t):
    r'export'
    return t


def t_RUN(t):
    r'run'
    return t


def t_PROOF(t):
    r'proof'
    return t


def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    if t.value in ['block', 'add', 'print', 'mine', 'export', 'run', 'proof']:
        t.type = t.value.upper()
    return t


def t_STRING(t):
    r'\"([^\\\n]|(\\.))*?\"'
    t.value = t.value[1:-1]
    return t


def t_NUMBER(t):
    r'\d+(\.\d+)?'
    t.value = float(t.value) if '.' in t.value else int(t.value)
    return t


def t_error(t):
    print(f"Lex error: '{t.value[0]}'")
    t.lexer.skip(1)


lexer = lex.lex()


class Block:
    def __init__(self, index, timestamp, data, previous_hash, proof=0):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.proof = proof
        self.hash = self.calc_hash()

    def calc_hash(self):
        s = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "data": self.data,
                "previous_hash": self.previous_hash,
                "proof": self.proof,
            },
            sort_keys=True,
        ).encode()
        return hashlib.sha256(s).hexdigest()


blockchain = []
current_data = {}


def reset_state():
    global blockchain, current_data
    blockchain = []
    current_data = {}


def p_program(p):
    "program : statement_list"
    p[0] = p[1]


def p_statement_list(p):
    """statement_list : statement
                      | statement_list statement"""
    p[0] = p[1] + [p[2]] if len(p) > 2 else [p[1]]


def p_statement(p):
    """statement : block_stmt
                 | add_stmt
                 | print_stmt
                 | mine_stmt
                 | export_stmt
                 | run_stmt"""
    p[0] = p[1]


def p_block_stmt(p):
    "block_stmt : BLOCK LBRACE attr_list RBRACE"
    a = p[3]
    if not {"timestamp", "data", "previous_hash"} <= a.keys():
        raise SyntaxError("missing block fields")
    try:
        ts = str(a["timestamp"])
        d = a["data"]
        ph = str(a["previous_hash"])
        pr = int(a.get("proof", 0))
    except Exception:
        raise TypeError("bad type in block")
    idx = len(blockchain)
    b = Block(idx, ts, d, ph, pr)
    blockchain.append(b)
    print(f"Block {idx} made, hash {b.hash[:8]}...")
    p[0] = b


def p_add_stmt(p):
    "add_stmt : ADD LBRACE key_value_list RBRACE"
    d = p[3]
    for k in d:
        if not isinstance(k, str):
            raise TypeError("key not string")
    current_data.update(d)
    print(f"Added: {d}")
    p[0] = d


def p_print_stmt(p):
    "print_stmt : PRINT"
    print("\n=== CHAIN ===")
    for b in blockchain:
        print(f"Block {b.index}:")
        print(f"  Time: {b.timestamp}")
        print(f"  Data: {b.data}")
        print(f"  Prev: {b.previous_hash}")
        print(f"  Proof: {b.proof}")
        print(f"  Hash: {b.hash}\n")
    p[0] = blockchain


def p_mine_stmt(p):
    "mine_stmt : MINE"
    if len(blockchain) < 2:
        print("Need more blocks")
        p[0] = False
        return
    ok = True
    for i in range(1, len(blockchain)):
        if blockchain[i].previous_hash != blockchain[i - 1].hash:
            print(f"Block {i} link broken!")
            ok = False
    if ok:
        print("Chain is good")
    p[0] = ok


def p_export_stmt(p):
    "export_stmt : EXPORT STRING"
    fn = p[2]
    out = {
        "chain": [
            {
                "index": b.index,
                "timestamp": b.timestamp,
                "data": b.data,
                "previous_hash": b.previous_hash,
                "proof": b.proof,
                "hash": b.hash,
            }
            for b in blockchain
        ],
        "current_data": current_data,
    }
    with open(fn, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Saved to {fn}")
    p[0] = fn


def p_run_stmt(p):
    "run_stmt : RUN"
    url = "http://localhost:5000"
    print(f"Flask app should be running at {url}")
    p[0] = url


def p_attr_list(p):
    """attr_list : attr
                 | attr_list COMMA attr"""
    p[0] = {**p[1], **p[3]} if len(p) > 2 else p[1]


def p_attr(p):
    "attr : ID COLON value"
    p[0] = {p[1]: p[3]}


def p_key_value_list(p):
    """key_value_list : key_value
                      | key_value_list COMMA key_value"""
    p[0] = {**p[1], **p[3]} if len(p) > 2 else p[1]


def p_key_value(p):
    "key_value : STRING COLON value"
    p[0] = {p[1]: p[3]}


def p_value(p):
    """value : STRING
             | NUMBER
             | LBRACE key_value_list RBRACE"""
    p[0] = p[1] if len(p) == 2 else p[2]


def p_error(p):
    if p:
        print(f"Syntax error at '{p.value}'")
    else:
        print("Syntax error at end of input")


parser = yacc.yacc()


def chain_as_dict():
    return {
        "length": len(blockchain),
        "blocks": [
            {
                "index": b.index,
                "timestamp": b.timestamp,
                "data": b.data,
                "previous_hash": b.previous_hash,
                "proof": b.proof,
                "hash": b.hash,
            }
            for b in blockchain
        ],
        "current_data": current_data,
    }


def execute_code(code, reset=False):
    if reset:
        reset_state()
    try:
        parser.parse(code, lexer=lexer)
        return True, chain_as_dict()
    except Exception as e:
        return False, str(e)
