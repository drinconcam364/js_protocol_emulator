module uart_tx #(
    parameter int CLK_HZ = 50_000_000,
    parameter int BAUD_RATE = 115_200,
    parameter int BYTE_WIDTH = 8
) (
    input logic clk,
    input logic rst_n,
    input logic [BYTE_WIDTH - 1:0] data,
    input logic valid, // data hold a byte i want to send
    output logic tx, // single bit being sent
    output logic ready // finished sending byte, can start sending another byte
);
    // Baud tick regs and params
    localparam int CLKS_PER_BIT = (CLK_HZ + BAUD_RATE/2) / BAUD_RATE;
    localparam int CLK_COUNTER_WIDTH = $clog2(CLKS_PER_BIT);
    logic [CLK_COUNTER_WIDTH - 1: 0] clk_counter;
    logic baud_tick;
    assign baud_tick = (clk_counter == CLK_COUNTER_WIDTH'(CLKS_PER_BIT - 1));
    logic accept;
    assign accept = valid && ready;

    // Calculating Baud Tick
    always_ff @(posedge clk) begin
        if (~rst_n) begin
            clk_counter <= {CLK_COUNTER_WIDTH{1'b0}};
        end else if (accept) begin
            clk_counter <= {CLK_COUNTER_WIDTH{1'b0}};
        end else if (clk_counter == CLKS_PER_BIT -1) begin
            clk_counter <= {CLK_COUNTER_WIDTH{1'b0}};
        end else begin
            clk_counter <= clk_counter + 1'b1;
        end
    end

    // Shift Register regs and params
    localparam int SHIFT_REG_WIDTH = BYTE_WIDTH + 2;
    logic [SHIFT_REG_WIDTH-1:0] shift_reg;
    logic [3:0] bits_sent;
    assign tx = shift_reg[0];

    // Changing Shift Register
    always_ff @(posedge clk) begin
        if (~rst_n) begin
            shift_reg <= {SHIFT_REG_WIDTH{1'b1}};
            bits_sent <= 4'd10;
        end else if (accept) begin
            shift_reg <= {1'b1, data, 1'b0};
            bits_sent <= 4'd0;  
        end else if (baud_tick && ~ready) begin
            shift_reg <= {1'b1, shift_reg[SHIFT_REG_WIDTH-1: 1]};
            bits_sent <= bits_sent + 1'd1;
        end
    end

    always_comb begin
        if (bits_sent == 4'd10) begin
            ready = 1'd1;
        end else begin
            ready = 1'd0;
        end
    end

endmodule