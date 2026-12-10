start:
; getc
; putc
; loop
start:
    inter 1
    addi a0 v0 0
    addi r0 v0 0
    subi r0 r0 $A ; Check if newline <-- This does not work!
    brz exit
    inter 0
    jmp start
exit:
    halt