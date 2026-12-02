; char *string = "Hello World!"
; while c != NULL:
;   putc(c)

puts:
    xor t0 t0 t0
    lw t0 str
loop_s:
    inter 0
    ; Load next char
    lb


str:
.string "Hello World!"