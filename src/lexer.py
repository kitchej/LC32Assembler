import shlex
from src.utils import *

def string(line, line_no):
    """
    Syntax;
        .string [string]
    """
    if len(line) != 2:
        syntax_error(Token(".string", TokenType.DIRECTIVE, line_no), msg="Cannot parse .string directive")
    in_string = bytearray(line[1].strip('\"'), encoding="utf-8")
    in_string.append(0)
    while (len(in_string) % 4) != 0:
        in_string.append(0)
    return Token(in_string, TokenType.MEMBLOCK, line_no)

def reserve(line, line_no):
    """
        Syntax;
            .reserve [size]
        """
    if len(line) != 3:
        syntax_error(Token(".reserve", TokenType.DIRECTIVE, line_no), msg="Cannot parse .reserve directive")
    try:
        size = int(line[1])
    except ValueError:
        syntax_error(Token("", TokenType.DEC_NUM, line_no), msg=f"Cannot convert {line[1]} to integer")
        return
    block = bytearray(0)
    while ((len(block) % 4) == 0) or (len(block) >= size):
        block.append(0)
    return Token(block, TokenType.MEMBLOCK, line_no)



def lexical_analysis(lines: list):
    tokens = []
    symbol_table = {}
    address = 0
    line_no = 1
    for line in [shlex.split(line) for line in lines]:
        # Directives
        if len(line) == 0:
            continue
        if line[0][0] == '.':
            if line[0] == ".string":
                tokens.append(string(line, line_no))
            elif line[0] == ".reserve":
                tokens.append(reserve(line, line_no))
            continue

        # All other lines
        for lexeme in line:
            # Comment
            if lexeme[0] == ';':
                line_no += 1
                break

            # Label
            elif lexeme[-1] == ':':
                label = lexeme.strip(':')
                if symbol_table.get(label):
                    syntax_error(line_no, msg=f"Label '{label}' is already defined on line {symbol_table.get(label)}")
                elif label.upper() in REGISTERS or label.upper() in OPCODES:
                    syntax_error(line_no, msg=f"Label '{label}' is a reserved keyword")
                else:
                    symbol_table.update({label: address})
                line_no += 1

            # Hex
            elif lexeme[0] == '$':
                tokens.append(Token(lexeme.strip('$'), TokenType.HEX_NUM, line_no))

            # Decimal number
            elif lexeme.isnumeric() or (lexeme[0] == '-' and lexeme[1:].isnumeric()):
                tokens.append(Token(lexeme, TokenType.DEC_NUM, line_no))

            # Symbol
            else:
                token = Token(lexeme, classify_symbol(lexeme), line_no)
                tokens.append(token)
                if token.type in [TokenType.OP_JUMP, TokenType.OP_NO_OPERAND,
                                  TokenType.OPR_ONE_OPERAND, TokenType.OPR_TWO_OPERAND,
                                  TokenType.OPR_THREE_OPERAND, TokenType.OPI_TWO_OPERAND,
                                  TokenType.OPI_THREE_OPERAND]:
                    address += 4
                    line_no += 1
    return tokens + [Token('', TokenType.END_OF_FILE, line_no)], symbol_table



