from src.utils import *

class Parser:
    def __init__(self, tokens, symbol_table, debug=False):
        self.tokens = tokens
        self.symbol_table = symbol_table
        self.line_no = 0
        self.debug = debug
    def parse_program(self):
        """
        Main Parse function
        Returns: linked list of Instruction objects
        """
        return self._parse_instruction_list()

    def _peek(self, how_far):
        """
        Look ahead to tokens coming up
        """
        if len(self.tokens) == 0:
            return Token("", TokenType.END_OF_FILE, 0)
        if how_far > len(self.tokens) or how_far < 0:
            parser_error(self.line_no,
                         f"\nParser.peek({how_far}) requested to peek beyond size of tokens list ({len(self.tokens) - 1})",
                         debug=self.debug)
        return self.tokens[how_far - 1]

    def _get_token(self):
        """
        Get token only
        """
        if len(self.tokens) == 0:
            return Token(0, "", TokenType.END_OF_FILE)
        return self.tokens.pop(0)

    def _expect(self, token_type):
        """
        Get token and check it against supplied token type
        """
        token = self._get_token()
        if token.type != token_type:
            syntax_error(token.line_no, f"got {token.type} but expected {token_type}", debug=self.debug)
        return token

    @staticmethod
    def _first(token, token_set):
        """
        Check if a token starts with a member of the supplied token set
        """
        return token.type in token_set

    def _parse_instruction_list(self):
        """
        Instruction_list = (MEMBLOCK | LABEL | Instruction) {MEMBLOCK | LABEL | Instruction}
        """
        next_token = self._peek(1)
        instruction_list = None
        current_instruction = None
        while next_token.type != TokenType.END_OF_FILE:
            if instruction_list is None:
                instruction_list = self._parse_Instruction()
                if instruction_list is None: # End of file reached
                    break
                current_instruction = instruction_list
            else:
                temp = current_instruction
                current_instruction = self._parse_Instruction()
                if instruction_list is None:
                    break
                temp.next = current_instruction
            next_token = self._peek(1)
            self.line_no += 1
        return instruction_list

    def _parse_Instruction(self):
        """
        Instruction      = ROpcode | IOpcode | JOpcode | OP_NO_OPERAND
        """
        token = self._peek(1)
        if token.type == TokenType.END_OF_FILE:
            return None
        if token.type == TokenType.MEMBLOCK:
            tok = self._expect(TokenType.MEMBLOCK)
            return MemBlock(data=tok.lexeme, line_no=tok.line_no)
        opcode = token.lexeme.upper()
        instruction = None
        if opcode in OP_NO_OPERAND_KEYWORDS:
            instruction = self._parse_OP_NO_OPERAND()
        elif opcode in OPR_ONE_OPERAND_KEYWORDS:
            instruction = self._parse_OPR_ONE_OPERAND()
        elif opcode in OPR_TWO_OPERAND_KEYWORDS:
            instruction = self._parse_OPR_TWO_OPERAND()
        elif opcode in OPR_THREE_OPERAND_KEYWORDS:
            instruction = self._parse_OPR_THREE_OPERAND()
        elif opcode in OPI_TWO_OPERAND_KEYWORDS:
            instruction = self._parse_OPI_TWO_OPERAND()
        elif opcode in OPI_THREE_OPERAND_KEYWORDS:
            instruction = self._parse_OPI_THREE_OPERAND()
        elif opcode in OP_JUMP_KEYWORDS:
            instruction = self._parse_OP_JUMP()
        else:
            syntax_error(token.line_no, f"Expected an opcode", debug=self.debug)

        return instruction

    def _parse_OP_NO_OPERAND(self):
        """
        OP_NO_OPERAND     = "NOP" | "HALT" | "RET" | "RETI"
        """
        opcode = self._expect(TokenType.OP_NO_OPERAND)
        return Instruction(opcode=opcode.lexeme, line_no=opcode.line_no)

    def _parse_OPR_ONE_OPERAND(self):
        """
        OPR_ONE_OPERAND   = "JALA"
        """
        opcode = self._expect(TokenType.OPR_ONE_OPERAND)
        src_tok = self._expect(TokenType.SYMBOL)
        src = self._vet_register(src_tok.lexeme)
        if src is None:
            syntax_error(src_tok.line_no, "expected a valid register", debug=self.debug)
        return Instruction(opcode=opcode.lexeme, src=src, line_no=opcode.line_no)

    def _parse_OPR_TWO_OPERAND(self):
        """
        OPR_TWO_OPERAND   = "NOT" | "LBI" | "LWI" | "SBI" | "SWI"
        """
        opcode = self._expect(TokenType.OPR_TWO_OPERAND)
        dest_tok = self._expect(TokenType.SYMBOL)
        src_tok = self._expect(TokenType.SYMBOL)
        dest = self._vet_register(dest_tok.lexeme)
        src = self._vet_register(src_tok.lexeme)
        if dest is None:
            syntax_error(dest_tok.line_no, "expected a valid register", debug=self.debug)
        if src is None:
            syntax_error(src_tok.line_no, "expected a valid register", debug=self.debug)
        return Instruction(opcode=opcode.lexeme, dest=dest, src=src, line_no=opcode.line_no)

    def _parse_OPR_THREE_OPERAND(self):
        """
        OPR_THREE_OPERAND = "ADD" | "AND" | "DIV" | "LBS" | "MULT" | "OR" | "RBS" | "SUB" | "XOR"
        """
        opcode = self._expect(TokenType.OPR_THREE_OPERAND)
        dest_tok = self._expect(TokenType.SYMBOL)
        src_tok = self._expect(TokenType.SYMBOL)
        dest = self._vet_register(dest_tok.lexeme)
        src = self._vet_register(src_tok.lexeme)
        if dest is None:
            syntax_error(dest_tok.line_no, "expected a valid register", debug=self.debug)
        if src is None:
            syntax_error(src_tok.line_no, "expected a valid register", debug=self.debug)
        shamt = 0
        trgt = 0
        if opcode.lexeme.upper() == "LBS" or opcode.lexeme.upper() == "RBS":
            shamt = self._parse_numerical_value()
        else:
            trgt_tok = self._expect(TokenType.SYMBOL)
            trgt = self._vet_register(trgt_tok.lexeme)
            if trgt is None:
                syntax_error(trgt_tok.line_no, "expected a valid register", debug=self.debug)
        return Instruction(opcode=opcode.lexeme, dest=dest, src=src, trgt=trgt, shamt=shamt, line_no=opcode.line_no)

    def _parse_OPI_THREE_OPERAND(self):
        """
        OPI_THREE_OPERAND = "ADDI" | "ANDI" | "ORI" | "SUBI" | "XORI"
        """
        opcode = self._expect(TokenType.OPI_THREE_OPERAND)
        dest_tok = self._expect(TokenType.SYMBOL)
        src_tok = self._expect(TokenType.SYMBOL)
        dest = self._vet_register(dest_tok.lexeme)
        src = self._vet_register(src_tok.lexeme)
        if dest is None:
            syntax_error(dest_tok.line_no, "expected a valid register", debug=self.debug)
        if src is None:
            syntax_error(src_tok.line_no, "expected a valid register", debug=self.debug)
        if not self._first(self._peek(1), [TokenType.HEX_NUM, TokenType.DEC_NUM]):
            syntax_error(self._peek(1).line_no, f"Expected a decimal or a hexadecimal value", debug=self.debug)
        imm16 = self._parse_numerical_value()
        return Instruction(opcode=opcode.lexeme, dest=dest, src=src, imm16=imm16, line_no=opcode.line_no)

    def _parse_OPI_TWO_OPERAND(self):
        """
        OPI_TWO_OPERAND   = "LB" | "LW" | "SB" | "SW" | "LEA"
        """
        opcode = self._expect(TokenType.OPI_TWO_OPERAND)
        dest_tok = self._expect(TokenType.SYMBOL)
        dest = self._vet_register(dest_tok.lexeme)
        if dest is None:
            syntax_error(dest_tok.line_no, "expected a valid register", debug=self.debug)

        if self._first(self._peek(1), [TokenType.HEX_NUM, TokenType.DEC_NUM]):
            imm16 = self._parse_numerical_value()
        else:
            label = self._expect(TokenType.SYMBOL)
            try:
                start = self.symbol_table[label.lexeme]
            except KeyError:
                syntax_error(label.line_no, msg=f"{label.lexeme} is not defined", debug=self.debug)
                return

            imm16 = ((self.line_no - (start // 4)) + 1)
            imm16 *= -1
        return Instruction(opcode=opcode.lexeme, dest=dest, imm16=imm16, line_no=opcode.line_no)

    def _parse_OP_JUMP(self):
        """
        OP_JUMP           = "BRN" | "BRP" | "BRZ" | "JAL" | "JMP" | "INTER"
        """
        opcode = self._expect(TokenType.OP_JUMP)
        if self._first(self._peek(1), [TokenType.HEX_NUM, TokenType.DEC_NUM]):
            offset26 = self._parse_numerical_value()
        else:
            label = self._expect(TokenType.SYMBOL)
            try:
                start = self.symbol_table[label.lexeme]
            except KeyError:
                syntax_error(label.line_no, msg=f"{label.lexeme} is not defined", debug=self.debug)
                return

            offset26 = ((self.line_no - (start // 4)) + 1)
            offset26 *= -1

        return Instruction(opcode=opcode.lexeme, offset26=offset26, line_no=opcode.line_no)

    def _parse_numerical_value(self):
        if not self._first(self._peek(1), [TokenType.HEX_NUM, TokenType.DEC_NUM]):
            syntax_error(self._peek(1).line_no, "Expected a decimal or a hexadecimal value", debug=self.debug)
        value = self._get_token()
        num = 0
        if value.type == TokenType.HEX_NUM:
            num = self._vet_hex_num(value.lexeme)
        elif value.type == TokenType.DEC_NUM:
            num = self._vet_dec_num(value.lexeme)
        return num

    @staticmethod
    def _vet_hex_num(value):
        try:
            return int(value, 16)
        except ValueError:
            return

    @staticmethod
    def _vet_dec_num(value):
        try:
            return int(value)
        except ValueError:
            return

    @staticmethod
    def _vet_register(value):
        try:
            return REGISTERS[value.upper()]
        except KeyError:
            return