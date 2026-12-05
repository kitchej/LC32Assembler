;start:
;    ; Sample test program for LC32 assembler
;    xor r0 r0 r0 ; Loop Counter
;    xor r1 r1 r1 ; Loop Guard
;    xor t0 t0 t0 ; Temporary for holding result of guard - counter
;    xor a0 a0 a0 ; Character to print
;    addi a0 a0 $30
;    addi r1 r1 75
;loop:
;    inter 0       ; putc
;    addi a0 a0 1
;    addi r0 r0 1  ; First, increment loop counter by 1
;    sub t0 r1 r0  ; Second, subtract loop counter from loop guard
;    brp loop
;    xor a0 a0 a0
;    addi a0 a0 $A ; \n
;    inter 0
;    halt
;str:
;.string "Hello World!"

start:
; getc
; putc
; loop
    inter 1
    xor a0 a0 a0
    addi a0 v0 0
    inter 0
    jmp start