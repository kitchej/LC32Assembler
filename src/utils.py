import sys
import traceback
from dataclasses import dataclass
from enum import Enum, auto
from typing import NamedTuple
import struct

KEYWORD_TABLE = {}
OP_NO_OPERAND_KEYWORDS = ["NOP", "HALT", "RET", "RETI"]
OPR_ONE_OPERAND_KEYWORDS = ["JALA"]
OPR_TWO_OPERAND_KEYWORDS = ["NOT", "LBI", "LWI", "SBI", "SWI"]
OPR_THREE_OPERAND_KEYWORDS = ["ADD", "AND", "DIV", "LBS", "MULT", "OR", "RBS", "SUB", "XOR"]
OPI_TWO_OPERAND_KEYWORDS = ["LB", "LW", "SB", "SW", "LEA"]
OPI_THREE_OPERAND_KEYWORDS = ["ADDI", "ANDI", "ORI", "SUBI", "XORI"]
OP_JUMP_KEYWORDS = ["BRN", "BRP", "BRZ", "JAL", "JMP", "INTER"]

INSTRUCTION_FORMATS = {
    "NOP": "R",
    "ADD": "R",
    "ADDI": "I",
    "AND": "R",
    "ANDI": "I",
    "BRN": "J",
    "BRP": "J",
    "BRZ": "J",
    "DIV": "R",
    "JAL": "J",
    "JMP": "J",
    "JALA": "R",
    "LB": "I",
    "LBI": "R",
    "LBS": "R",
    "LW": "I",
    "LWI": "R",
    "MULT": "R",
    "NOT": "R",
    "OR": "R",
    "ORI": "I",
    "RBS": "R",
    "RET": "J",
    "SB": "I",
    "SBI": "R",
    "SUB": "R",
    "SUBI": "I",
    "SW": "I",
    "SWI": "R",
    "INTER": "J",
    "XOR": "R",
    "XORI": "I",
    "HALT": "R",
    "RETI": "J",
    "LEA" : "I"
}

REGISTERS = {
    "R0": 0,
    "R1": 1,
    "R2": 2,
    "R3": 3,
    "R4": 4,
    "R5": 5,
    "R6": 6,
    "R7": 7,
    "RA": 8,
    "A0": 9,
    "A1": 10,
    "A2": 11,
    "V0": 12,
    "V1": 13,
    "SP": 14,
    "SF": 15,
    "T0": 16,
    "T1": 17,
    "T2": 18,
    "T3": 19,
    "T4": 20,
    "T5": 21,
    "T6": 22,
    "T7": 23,
}

OPCODES = {
    'NOP': 0,
    'ADD': 1,
    'ADDI': 2,
    'AND': 3,
    'ANDI': 4,
    'BRN': 5,
    'BRP': 6,
    'BRZ': 7,
    'DIV': 8,
    'JAL': 9,
    'JMP': 10,
    'JALA': 11,
    'LB': 12,
    'LBI': 13,
    'LBS': 14,
    'LW': 15,
    'LWI': 16,
    'MULT': 17,
    'NOT': 18,
    'OR': 19,
    'ORI': 20,
    'RBS': 21,
    'RET': 22,
    'SB': 23,
    'SBI': 24,
    'SUB': 25,
    'SUBI': 26,
    'SW': 27,
    'SWI': 28,
    'INTER': 29,
    'XOR': 30,
    'XORI': 31,
    'HALT': 32,
    'RETI': 33,
    'LEA' : 34,
}

@dataclass
class Symbol:
    def __init__(self, name, address):
        self.name = name
        self.address = address

    def __str__(self):
        return self.name

    def __repr__(self):
        return f"{self.name=}\n{self.address}"

@dataclass
class String(Symbol):
    def __init__(self, name, address, string):
        super().__init__(name, address)
        self.string = string
        self.size = len(self.string)
        while (self.size % 4) != 0:
            self.string.append('\x00')
            self.size = len(self.string)

    def __repr__(self):
        return f"{self.name=}\n{self.size=}\n{self.size=}\n{self.string=}\n"


@dataclass
class ReservedBlock(Symbol):
    """Must be divisible by 4, assembler should enforce this"""
    def __init__(self, name, address, size, fill):
        super().__init__(name, address)
        self.size = size
        self.fill = fill

    def __repr__(self):
        return f"{self.name=}\n{self.size=}\n{self.fill=}\n{self.size=}"

class TokenType(Enum):
    END_OF_FILE = auto()

    # Opcodes
    OP_NO_OPERAND = auto()
    OPR_ONE_OPERAND = auto()
    OPR_TWO_OPERAND = auto()
    OPR_THREE_OPERAND = auto()
    OPI_TWO_OPERAND = auto()
    OPI_THREE_OPERAND = auto()
    OP_JUMP = auto()

    # Other tokens
    HEX_NUM = auto()
    DEC_NUM = auto()
    SYMBOL = auto()
    LABEL = auto()
    DIRECTIVE = auto()
    MEMBLOCK = auto()


@dataclass
class Instruction:
    opcode: any = None
    dest: int = 0
    src: int = 0
    trgt: int = 0
    imm16: int = 0
    shamt: int = 0
    offset26: int = 0
    line_no: int = 0
    next = None

    def __str__(self):
        if INSTRUCTION_FORMATS[self.opcode.upper()] == "R":
            return f"Line {self.line_no}: {self.opcode} {self.dest=} {self.src=} {self.trgt=} {self.shamt=}"
        elif INSTRUCTION_FORMATS[self.opcode.upper()] == "I":
            return f"Line {self.line_no}: {self.opcode} {self.dest=} {self.src=} {self.imm16=}"
        elif INSTRUCTION_FORMATS[self.opcode.upper()] == "J":
            return f"Line {self.line_no}: {self.opcode} {self.offset26=}"


@dataclass
class MemBlock:
    data: any = None
    line_no: int = 0
    next = None

    def __str__(self):
        return f"Line {self.line_no}: Memory Block of size {len(self.data)}. Preview: {self.data[:16]}"


for words, _type in [
    (OP_NO_OPERAND_KEYWORDS, TokenType.OP_NO_OPERAND),
    (OPR_ONE_OPERAND_KEYWORDS, TokenType.OPR_ONE_OPERAND),
    (OPR_TWO_OPERAND_KEYWORDS, TokenType.OPR_TWO_OPERAND),
    (OPR_THREE_OPERAND_KEYWORDS, TokenType.OPR_THREE_OPERAND),
    (OPI_TWO_OPERAND_KEYWORDS, TokenType.OPI_TWO_OPERAND),
    (OPI_THREE_OPERAND_KEYWORDS, TokenType.OPI_THREE_OPERAND),
    (OP_JUMP_KEYWORDS, TokenType.OP_JUMP),
]:
    for w in words:
        KEYWORD_TABLE[w] = _type


class Token(NamedTuple):
    lexeme: str | bytearray
    type: TokenType
    line_no: int

def classify_symbol(lexeme: str) -> TokenType:
    """Return the opcode token type if lexeme is reserved, else SYMBOL."""
    return KEYWORD_TABLE.get(lexeme.upper(), TokenType.SYMBOL)


def encode_rtype(opcode, dest, src, trgt, shamt):
    """
    R-type format:
    **OPCODE** [31-26: 6 bits] | **DEST** [25-21: 5 bits] | **SRC** [20-16: 5 bits] | **TRGT** [15-11: 5 bits] |**SHMAT** [10-6: 5 bits] | **Unused** [5-0: 6 bits]
    """
    instruction = (((opcode & 0x3F) << 26) |
                   ((dest & 0x1F) << 21) |
                   ((src & 0x1F) << 16) |
                   ((trgt & 0x1F) << 11) |
                   ((shamt & 0x1F) << 6))
    return instruction & 0xFFFFFFFF


def encode_itype(opcode, dest, src, imm16):
    """
    I-type format:
    **OPCODE** [31-26: 6 bits] | **DEST** [25-21: 5 bits] | **SRC** [20-16: 5 bits] | **IMM-16** [15-0: 16 bits]
    """
    instruction = (((opcode & 0x3F) << 26) |
                   ((dest & 0x1F) << 21) |
                   ((src & 0x1F) << 16) |
                   (imm16 & 0xFFFF))
    return instruction & 0xFFFFFFFF


def encode_jtype(opcode, offset26):
    """
    J-type format:
    [opcode:6][offset26:26]
    Bits: 31-26  25-0
    """
    instruction = (((opcode & 0x3F) << 26) |
                   (offset26 & 0x3FFFFFF))
    return instruction & 0xFFFFFFFF


def write_uint32_to_buffer(buffer, offset, value: int):
    """
    Write a 32-bit unsigned integer to a byte buffer in little-endian format.

    Args:
        buffer: bytearray to write to
        offset: byte offset in the buffer
        value: 32-bit unsigned integer value
    """
    buffer[offset:offset + 4] = struct.pack('<I', value)

def write_bytes_to_buffer(buffer, offset, value: bytes):
    """
    Write a string of raw bytes to a byte buffer in little-endian format.

    Args:
        buffer: bytearray to write to
        offset: byte offset in the buffer
        value: bytes-like object
    """
    buffer[offset:offset + 4] = struct.pack('<4B', value[0], value[1], value[2], value[3])

def print_word_hexdump(buffer, start_offset, end_offset):
    """
    Print a 4-byte-per-row hexdump of the buffer, reading each row as a
    little-endian uint32_t (matching memoryController::readWord's byte assembly), so the
    printed value is exactly what the CPU will decode -- no manual byte
    reversal needed to compare against expected instruction values.

    Equivalent to: hexdump -e '"%08_ax: " 1/4 "%08x" "\\n"' dummy_file.bin
    """
    for offset in range(start_offset, end_offset, 4):
        word = struct.unpack_from('<I', buffer, offset)[0]
        print(f"{offset:08x}: {word:08x}")


class MissingErrorArgument(Exception):
    def __init__(self, msg):
        self.msg = msg
        super().__init__(self.msg)


class TooManyArguments(Exception):
    def __init__(self, msg):
        self.msg = msg
        super().__init__(self.msg)


def syntax_error(token, expected=None, msg=None):
    """
    For bad syntax in the input program
    """
    print("SYNTAX ERROR: ", end='')
    if expected is None and msg is not None:
        print(msg)
    elif msg is None and expected is not None:
        print(f"Syntax error on line {token.line_no}: '{token.lexeme}'\nExpected {expected}, "
              f"but got {token.type} instead.")

    elif msg and expected:
        raise TooManyArguments("Cannot supply both a msg and an expected token")
    elif msg is None and expected is None:
        raise MissingErrorArgument("Must supply either a msg or an expected token")
    traceback.print_stack()
    sys.exit(5)


def parser_error(line_no, msg):
    """
    For when parser itself fails
    """
    print(f"Parser error while parsing line {line_no}: {msg}")
    traceback.print_stack()
    sys.exit(6)


def assembler_error(instruction, msg):
    """
    For when the assembling step breaks
    """
    print(f"Error while assembling {instruction} instruction: {msg}")
    traceback.print_stack()
    sys.exit(7)


def general_error(msg, exit_code):
    print(msg)
    traceback.print_stack()
    sys.exit(exit_code)