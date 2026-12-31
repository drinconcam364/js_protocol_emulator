/*
 * Copyright (c) 2024 Danilo Rincon Camacho
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none

module tt_um_drinconcam364_protocol_emulator (
    input  logic [7:0] ui_in,    // Dedicated inputs
    output logic [7:0] uo_out,   // Dedicated outputs
    input  logic [7:0] uio_in,   // IOs: Input path
    output logic [7:0] uio_out,  // IOs: Output path
    output logic [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  logic       ena,      // always 1 when the design is powered, so you can ignore it
    input  logic       clk,      // clock
    input  logic       rst_n     // reset_n - low to reset
);

  // All output pins must be assigned. If not used, assign to 0.
  //assign uo_out  = ui_in + uio_in;  // Example: ou_out is the sum of ui_in and uio_in
  //assign uio_out = 0;
  //assign uio_oe  = 0;

  // logic send_meta, send_synced, send_prev;
  // always_ff @(posedge clk) begin
  //   if (~rst_n) begin
  //     send_meta <= 1'b0;
  //     send_synced <= 1'b0;
  //     send_prev <= 1'b0;
  //   end else begin
  //     send_meta <= uio_in[1];
  //     send_synced <= send_meta;
  //     send_prev <= send_synced;
  //   end
  // end

  // logic valid, tx, ready, tx_oe;
  // assign valid = send_synced && ~send_prev;
  // uart_tx uart_tx1(
  //   .clk(clk),
  //   .rst_n(rst_n),
  //   .data(ui_in),
  //   .valid(valid),
  //   .tx(tx),
  //   .ready(ready)
  // );
  // assign uio_out = {7'b0, tx};
  // assign uo_out = {7'b0, ~ready};
  // assign uio_oe  = {7'b0, tx_oe};

  // always_ff @(posedge clk) begin
  //     if (~rst_n) tx_oe <= 1'b0;   // input during reset
  //     else        tx_oe <= 1'b1;   // output afterward
  // end

  typedef enum logic [1:0] {
    CMD_READ = 2'b00,
    CMD_ADDR = 2'b01,
    CMD_DATA_LOW = 2'b10,
    CMD_WRITE = 2'b11
  } cmd_t;

  logic en, we;
  logic [7:0] addr;
  logic [15:0] wdata, rdata;

  imem mem(
    .clk(clk),
    .en(en),
    .we(we),
    .addr(addr),
    .wdata(wdata),
    .rdata(rdata)
  );

  always_ff @(posedge clk) begin
    if (~rst_n) begin
      en <= 1'b0;
      we <= 1'b0;
      addr <= 8'd0;
      wdata <= 16'd0;
    end else begin
      en<= 1'b0;
      we <= 1'b0;
      case (ui_in[7:6])
        CMD_READ: begin
          en <= 1'b1;
        end
        CMD_ADDR: begin
          addr <= uio_in;
        end
        CMD_DATA_LOW: begin
          wdata[7:0] <= uio_in;
        end
        CMD_WRITE: begin
          wdata[15:8] <= uio_in;
          we <= 1'b1;
          en <= 1'b1;
        end
      endcase
    end
  end

  assign uo_out = ui_in[0] == 1'd1 ? rdata[15:8] : rdata[7:0];
  assign uio_out = 8'd0;
  assign uio_oe = 8'd0;
  // List all unused inputs to prevent warnings
  wire _unused = &{ena, ui_in[5:1], 1'b0};

endmodule
