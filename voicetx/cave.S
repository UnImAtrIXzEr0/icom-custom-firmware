@ Voice-TX profile for ICAP apps FDV / M17 (IC-705 E 1.41, on top of SQ6EMM 20261204v17)
@ Cave: 0x20373700..0x2037385F (unreferenced zero padding in the v17 image)
        .syntax unified
        .thumb
        .section .cave, "ax"
        .global voice_table
@ new mode table: 4-byte name, period/100ms, slot offset/100ms, txmax/100ms
voice_table:
        .ascii "FT8\0"
        .hword 150, 5, 135
        .ascii "Q65\0"
        .hword 600, 10, 550
        .ascii "JT4\0"
        .hword 600, 10, 500
        .ascii "PI4\0"
        .hword 600, 0, 595
        .ascii "WSPR"
        .hword 1200, 10, 1110
        .ascii "FDV\0"                @ index 5: voice profile
        .hword 2, 0, 1800             @ 200 ms grid, no offset, max 180 s per TX
        .ascii "M17\0"                @ index 6: voice profile
        .hword 2, 0, 1800
        .ascii "\0\0\0\0"             @ index 7: unknown app (same as stock default)
        .hword 600, 10, 585
        .balign 4

@ called instead of "strb r3,[r5,#0x400]" in the arming function (r7 = table index, r5 = ICAP state)
@ +0x400: 0 = stock beacon rules (USB-D), 2 = voice profile. APRS (cold runtime) still writes 1 later.
        .global vt_flag
        .thumb_func
vt_flag:
        sub.w   ip, r7, #5
        cmp.w   ip, #1
        ite     ls
        movls.w ip, #2
        movhi.w ip, #0
        strb.w  ip, [r5, #0x400]
        bx      lr

@ mode gate (replaces the 0x110 / 0x70 compare). Returns Z=1 when the mode is allowed.
@ word at [sp,#4]: bits 4..7 = mode (1 USB, 7 FM), bit 8 = DATA
        .global vt_mode
        .thumb_func
vt_mode:
        ldrb.w  r2, [r4, #0x400]
        ldr     r3, [sp, #4]
        and.w   r3, r3, #0x1f0
        cbz     r2, 1f
        cmp     r2, #2
        bne     2f
        cmp.w   r3, #0x110            @ voice profile: USB-D needs DATA MOD = WLAN like the beacons
        beq     3f
        bic.w   r3, r3, #0x100        @ voice profile: FM and FM-D
2:      cmp     r3, #0x70             @ APRS (1): FM only, as before
        bx      lr
3:      ldr     r2, =0x203eaa00
        ldrb.w  r2, [r2, #0xc9]
        cmp     r2, #3
        bx      lr
1:      cmp.w   r3, #0x110            @ stock: USB-D
        bx      lr

@ clock gate: voice profile does not need the locked minute clock. Z=1 = ok.
        .global vt_clk
        .thumb_func
vt_clk:
        ldrb.w  r3, [r4, #0x400]
        cmp     r3, #2
        it      eq
        bxeq    lr
        ldr     r3, =0x204e7000
        ldr.w   r3, [r3, #0xe8c]
        cmp     r3, #1
        bx      lr
        .ltorg
