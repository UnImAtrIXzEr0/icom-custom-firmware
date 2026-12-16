SECTIONS {
  .cave   0x20373700 : { *(.cave) }
  .s_clk  0x20373d7a : { *(.s_clk) }
  .s_mode 0x20373d8a : { *(.s_mode) }
  .s_cnt  0x2037cd72 : { *(.s_cnt) }
  .s_flag 0x2037ce6c : { *(.s_flag) }
  .s_lit1 0x2037cf84 : { *(.s_lit1) }
  .s_lit2 0x2037cfa8 : { *(.s_lit2) }
}
