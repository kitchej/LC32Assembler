; char *string = "Hello World!"
; while c != NULL:
;   putc(c)

puts:
    xor t0 t0 t0
    lea t0 str
    lbi a0 t0
loop_s:
    inter 0
    addi t0 t0 1
    lbi a0 t0
    or a0 a0 a0
    brp loop_s
    halt
str:
.string "Hello World!"