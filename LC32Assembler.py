"""
Tokens:

OP_NO_OPERAND     = "NOP" | "HALT" | "RET" | "RETI"
OPR_ONE_OPERAND   = "JALA"
OPR_TWO_OPERAND   = "NOT" | "LBI" | "LWI" | "SBI" | "SWI"
OPR_THREE_OPERAND = "ADD" | "AND" | "DIV" | "LBS" | "MULT" | "OR" | "RBS" | "SUB" | "XOR"
OPI_THREE_OPERAND = "ADDI" | "ANDI" | "ORI" | "SUBI" | "XORI"
OPI_TWO_OPERAND   = "LB" | "LW" | "SB" | "SW"
OP_JUMP           = "BRN" | "BRP" | "BRZ" | "JAL" | "JMP" | "INTER"
CHAR              = a..z  | A..Z
STRING            = (")(char){char}(")
DIGIT             = [-] 0..9
HEX_DIGIT         = DIGIT | a..f | A..F
REGISTER          = (a, r, s, t, v) DIGIT {DIGIT}


Grammar:

Program          = Instruction_list
Instruction_list = (DIRECTIVE | LABEL | Instruction) {DIRECTIVE | LABEL | Instruction}
Instruction      = ROpcode | IOpcode | JOpcode | OP_NO_OPERAND
ROpocde          = OPR_ONE_OPERAND symbol | OPR_TWO_OPERAND symbol symbol | OPR_THREE_OPERAND symbol symbol symbol
IOpcode          = OPI_TWO_OPERAND symbol (HEX_NUM | DEC_NUM) | OPI_THREE_OPERAND symbol symbol (HEX_NUM | DEC_NUM)
JOpcode          = OP_JUMP (label | HEX_HUM | DEC_NUM)
dest             = symbol
src              = symbol
trgt             = symbol
imm16            = hex_num | dec_num
offset26         = hex_num | dec_num
directive        = .symbol
label            = symbol:
hex_num          = $HEX_DIGIT {HEX_DIGIT}
dec_num          = DIGIT {DIGIT}
symbol           = CHAR {CHAR | DIGIT}
"""
import argparse
from src.parser import Parser
from src.utils import *
from src.lexer import lexical_analysis

PARSER = argparse.ArgumentParser(description="Assembler for the LC32")
PARSER.add_argument("filename", help="Assembly file to assemble")
PARSER.add_argument("-d", "--debug", action="store_true", help="Print debugging output")
PARSER.add_argument("-x", "--hexdump", action="store_true", help="Show hex dump of executable")
PARSER.add_argument("-o", "--output", help="Path to outputfile")
PARSER.add_argument("-k", "--kernal", action="store_true", help="Assemble system kernal")
ARGS = PARSER.parse_args()

def assemble_kernal(kernal_funcs: list, program_list, symbol_table):
    exe = assemble_executable(program_list)
    kernal_rom = bytearray(0x4000)
    kernal_rom[:len(exe)] = exe
    interrupt_table_start = 0x3FFC
    next_entry = 0

    for vector, kernal_func in enumerate(kernal_funcs):
        offset = interrupt_table_start - next_entry
        if not len(exe) < offset <= interrupt_table_start:
            general_error(f"Error while adding {kernal_func} to interrupt table: No more room in interrupt table\n"
                          f"{offset=} but range is {len(exe)} to {interrupt_table_start}", 8)

        try:
            address = symbol_table[kernal_func]  # Covert from word offset to byte offset
        except KeyError:
            general_error(f"{kernal_func} is not defined in the symbol table. "
                          f"It must be defined before adding to the interrupt table.", 10)
            return
        entry = interrupt_table_start - (vector * 4)
        write_uint32_to_buffer(kernal_rom, entry, address)
        if ARGS.debug:
            print(f"{kernal_func=}, address={symbol_table[kernal_func]}")
        next_entry += 4

    if ARGS.hexdump:
        print_word_hexdump(kernal_rom, next_entry, len(kernal_rom))
    return kernal_rom


def assemble_executable(program_list):
    instructions = []
    curr = program_list
    offset = 0
    while curr is not None:
        # Handle Memory Blocks
        if isinstance(curr, MemBlock):
            block = curr.data
            window_start = 0
            window_end = 4
            while window_end <= len(block):
                instructions.append(block[window_start:window_end])
                window_start = window_end
                window_end += 4
            curr = curr.next
            continue
        opcode = curr.opcode.upper()
        try:
            instr_format = INSTRUCTION_FORMATS[opcode]
        except KeyError:
            assembler_error(curr.opcode, f"{opcode} has an unknown format", debug=ARGS.debug)
            return
        try:
            opcode = OPCODES[opcode]
        except KeyError:
            assembler_error(curr.opcode, f"{opcode} is not a valid instruction", debug=ARGS.debug)
            return

        if instr_format == "R":
            instructions.append(encode_rtype(opcode, curr.dest, curr.src, curr.trgt, curr.shamt))
        elif instr_format == "I":
            instructions.append(encode_itype(opcode, curr.dest, curr.src, curr.imm16))
        elif instr_format == "J":
            instructions.append(encode_jtype(opcode, curr.offset26))
        curr = curr.next

    buffer = bytearray(len(instructions) * 4)
    for instr in instructions:
        if isinstance(instr, bytearray):
            write_bytes_to_buffer(buffer, offset, instr)
        else:
            write_uint32_to_buffer(buffer, offset, instr)
        offset += 4
    if ARGS.hexdump:
        print_word_hexdump(buffer, 0, offset)
        pass
    return buffer


def main():
    try:
        with open(ARGS.filename, 'r') as file:
            input_program = file.readlines()
    except FileNotFoundError:
        print(f"Could not open {ARGS.filename} because it does not exist")
        sys.exit(2)
    except PermissionError:
        print(f"Could not open {ARGS.filename} because user does not have permission")
        sys.exit(3)
    except OSError:
        print(f"Could not open {ARGS.filename}")
        sys.exit(4)
    instruction_offset = 0
    data_offset = 0
    # Lexical analysis
    print("Analyzing file")
    tokens, symbol_table = lexical_analysis(input_program, ARGS.debug)
    # Parse
    print("Parsing file")
    parser = Parser(tokens, symbol_table, ARGS.debug)
    program_list = parser.parse_program()
    if ARGS.debug:
        curr = program_list
        while curr is not None:
            print(curr)
            curr = curr.next
        print("Symbols: ")
        print(parser.symbol_table)
    # Convert to LC32 machine code
    if ARGS.kernal:
        print("Building kernal")
        executable = assemble_kernal(["putc", "getc"], program_list, parser.symbol_table)
    else:
        print("Assembling executable")
        executable = assemble_executable(program_list)

    if ARGS.output:
        outfile = ARGS.output
    else:
        outfile = "program.out"
    try:
        with open(outfile, "wb") as file:
            file.write(executable)
    except FileNotFoundError:
        print(f"Could not open {outfile} because it does not exist")
        sys.exit(5)
    except PermissionError:
        print(f"Could not open {outfile} because user does not have permission")
        sys.exit(6)
    except OSError:
        print(f"Could not open {outfile}")
        sys.exit(7)
    print(f"Wrote {len(executable)} bytes to {outfile}")


if __name__ == '__main__':
    main()
