        .syntax unified
        .thumb
@ FUN_20373d38: clock check 0x20373d7a..0x20373d83 (10 bytes)
        .section .s_clk, "ax"
        bl      vt_clk
        bne.n   0x20373dda
        nop
        nop
@ FUN_20373d38: mode check 0x20373d8a..0x20373da1 (24 bytes)
        .section .s_mode, "ax"
        bl      vt_mode
        bne.n   0x20373de2
        b.n     0x20373da2
        .rept 8
        nop
        .endr
@ FUN_2037cce2: table loop count 5 -> 7 at 0x2037cd72
        .section .s_cnt, "ax"
        cmp     r7, #7
@ FUN_2037cce2: strb r3,[r5,#0x400] at 0x2037ce6c
        .section .s_flag, "ax"
        bl      vt_flag
@ literal pool: table pointers
        .section .s_lit1, "a"
        .word   voice_table
        .section .s_lit2, "a"
        .word   voice_table - 0x80
