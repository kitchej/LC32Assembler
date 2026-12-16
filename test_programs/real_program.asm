; STACK TEST
addi r0 r0 $FFFF

; Load 1
swi sp r0
subi sp sp 4
; Load 2
addi r0 r0 $2
swi sp r0
; retrieve top
lwi r1 sp
halt

