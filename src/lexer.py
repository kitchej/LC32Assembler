import shlex
from src.utils import *

def string(line, line_no, debug=False):
    """
    Syntax;
        .string [string]
    """
    if len(line) != 2:
        syntax_error(line_no, msg="Cannot parse .string directive", debug=debug)
    processed_str = line[1].encode('utf-8').decode('unicode_escape') # enables escaped characters
    in_string = bytearray(processed_str, encoding="utf-8")
    in_string.decode("utf-8")
    in_string.append(0)
    while (len(in_string) % 4) != 0:
        in_string.append(0)
    return Token(in_string, TokenType.MEMBLOCK, line_no)

def reserve(line, line_no, debug=False):
    """
    Syntax;
        .reserve [size]
    """
    if len(line) != 2:
        syntax_error(line_no, msg="Cannot parse .reserve directive", debug=debug)
    try:
        size = int(line[1])
    except ValueError:
        syntax_error(line_no, msg=f"Cannot convert {line[1]} to integer", debug=debug)
        return
    if size % 4 != 0:
        syntax_error(line_no, msg="reserved size must be a multiple of 4", debug=debug)
    block = bytearray(0)
    while len(block) < size:
        block.append(0)
    return Token(block, TokenType.MEMBLOCK, line_no)



def lexical_analysis(lines: list, debug=False):
    tokens = []
    symbol_table = {}
    address = 0
    line_no = 1
    for line in [shlex.split(line, comments=';') for line in lines]:
        # Directives
        if len(line) == 0:
            line_no += 1
            continue
        elif line[0] == ';':
            line_no += 1
            continue
        elif line[0][0] == '.':
            if line[0] == ".string":
                data = string(line, line_no)
                tokens.append(data)
                address += len(data.lexeme)
            elif line[0] == ".reserve":
                data = reserve(line, line_no)
                tokens.append(data)
                address += len(data.lexeme)
            else:
                syntax_error(line_no, f"Unrecognized directive '{line[0]}'", debug=debug)
            line_no += 1
            continue

        # All other lines
        for lexeme in line:
            # Comment
            if lexeme[0] == ';':
                break

            # Label
            elif lexeme[-1] == ':':
                label = lexeme.strip(':')
                if symbol_table.get(label) is not None:
                    syntax_error(line_no, msg=f"Label '{label}' is already defined", debug=debug)
                elif label.upper() in REGISTERS or label.upper() in OPCODES:
                    syntax_error(line_no, msg=f"Label '{label}' is a reserved keyword", debug=debug)
                else:
                    symbol_table.update({label: address})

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



