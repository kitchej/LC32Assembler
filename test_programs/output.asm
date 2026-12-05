; char *string = "Hello World!"
; while c != NULL:
;   putc(c)

puts:
    xor r0 r0 r0
    lea r0 str
    lbi a0 r0
loop_s:
    inter 0
    addi r0 r0 1
    lbi a0 r0
    and t0 a0 a0
    brp loop_s
    brn loop_s
    halt
str:
.string "Hello World!\n"