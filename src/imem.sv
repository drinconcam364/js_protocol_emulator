module imem #(
    parameter int BYTE_WIDTH = 8
) (
    input logic clk,
    input logic en,
    input logic we,
    input logic [BYTE_WIDTH - 1:0] addr,
    input logic [15:0] wdata,
    output logic[15:0] rdata
);
    RM_IHPSG13_1P_256x16_c2_bm_bist sram(
        .A_CLK(clk),
        .A_MEN(en),
        .A_WEN(we),
        .A_REN(~we),
        .A_ADDR(addr),
        .A_DIN(wdata),
        .A_DOUT(rdata),
        .A_BM({16{1'b1}}),
        .A_DLY(1'b1),
        .A_BIST_EN(1'b0),
        .A_BIST_CLK(1'b0),
        .A_BIST_MEN(1'b0),
        .A_BIST_WEN(1'b0),
        .A_BIST_REN(1'b0),
        .A_BIST_ADDR({8{1'b0}}),
        .A_BIST_DIN({16{1'b0}}),
        .A_BIST_BM({16{1'b0}})
    );
endmodule