start:
; getc
; putc
; loop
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
start_test:
    inter 1
    addi a0 v0 0
    addi r0 v0 0
    subi r0 r0 $A ; Check if newline
    brz exit
    inter 0
    jmp start_test
exit:
    halt
str:
.string "Press 'Enter' to quit\n"