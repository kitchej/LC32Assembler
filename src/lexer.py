import shlex
from src.utils import *

def lexical_analysis(lines: list):
    tokens = []
    symbol_table = {}
    instr_number = 1
    line_no = 1
    for line in [shlex.split(line, comments=';') for line in lines]:
        for lexeme in line:
            if lexeme[0] == '.':
                # Directive
                break
            elif lexeme[0] == ';':  # Comment, ignore rest
                break
            elif lexeme[-1] == ':':  # Label
                label = lexeme.strip(':')
                if symbol_table.get(label):
                    syntax_error(line_no, msg=f"Label '{label}' is already defined on line {symbol_table.get(label)}")
                elif label.upper() in REGISTERS or label.upper() in OPCODES:
                    syntax_error(line_no, msg=f"Label '{label}' is a reserved keyword")
                else:
                    symbol_table.update({label: instr_number})
                line_no += 1

            elif lexeme[0] == '$':  # Hex
                tokens.append(Token(lexeme.strip('$'), TokenType.HEX_NUM, line_no))
            elif lexeme.isnumeric() or (lexeme[0] == '-' and lexeme[1:].isnumeric()):  # Decimal number
                tokens.append(Token(lexeme, TokenType.DEC_NUM, line_no))
            else:  # Symbol
                token = Token(lexeme, classify_symbol(lexeme), line_no)
                tokens.append(token)
                if token.type in [TokenType.OP_JUMP, TokenType.OP_NO_OPERAND,
                                  TokenType.OPR_ONE_OPERAND, TokenType.OPR_TWO_OPERAND,
                                  TokenType.OPR_THREE_OPERAND, TokenType.OPI_TWO_OPERAND,
                                  TokenType.OPI_THREE_OPERAND]:
                    instr_number += 1
                    line_no += 1
    return tokens + [Token('', TokenType.END_OF_FILE, line_no)], symbol_table



