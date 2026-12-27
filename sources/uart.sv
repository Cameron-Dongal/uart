module uart #(
    parameter int unsigned CLK_FREQ = 100_000_000,
    parameter int unsigned BAUD_RATE = 115_200,
    parameter int unsigned FIFO_DEPTH = 256
) (
    input wire clk,
    input wire reset,

    input wire rxd,
    output wire txd,

    input wire [7:0] tx_data,
    input wire tx_valid,
    output wire tx_ready,

    output wire [7:0] rx_data,
    output wire rx_valid,
    input wire rx_ready,

    output wire rx_overflow,
    output wire tx_overflow,
    output wire framing_error
);

//instantiate baud gen for tx
logic baud_tx;
baud_gen #(
    .CLK_FREQ (CLK_FREQ),
    .BAUD_RATE(BAUD_RATE)
) baud_gen_tx (
    .clk  (clk),
    .reset(reset),
    .baud (baud_tx)
);

//instantiate os_tick for rx using baud_gen module
logic os_tick;
baud_gen #(
    .CLK_FREQ (CLK_FREQ),
    .BAUD_RATE(16 * BAUD_RATE)
) os_tick_rx (
    .clk  (clk),
    .reset(reset),
    .baud (os_tick)
);

//instantiate rx
logic [7:0] rx_fsm_data;
logic rx_fsm_valid;
rx_fsm rx_inst (
    .clk(clk),
    .reset(reset),
    .os_tick(os_tick),
    .rxd(rxd),
    .rx_data(rx_fsm_data),
    .rx_valid(rx_fsm_valid),
    .framing_error(framing_error)
);

//rx fifo
logic rx_fifo_full;
logic rx_fifo_empty;
assign rx_valid = !rx_fifo_empty;
fifo #(
    .WIDTH(8),
    .DEPTH(FIFO_DEPTH)
) rx_fifo_inst (
    .clk(clk),
    .reset(reset),
    .wr_en(rx_fsm_valid),
    .wr_data(rx_fsm_data),
    .rd_en(rx_valid && rx_ready),
    .rd_data(rx_data),
    .full(rx_fifo_full),
    .empty(rx_fifo_empty),
    .overflow(rx_overflow)
);

//tx fifo
logic [7:0] tx_fifo_rd_data;
logic tx_fifo_full;
logic tx_fifo_empty;
logic tx_fsm_ready;
assign tx_ready = !tx_fifo_full;
fifo #(
    .WIDTH(8),
    .DEPTH(FIFO_DEPTH)
) tx_fifo_inst (
    .clk(clk),
    .reset(reset),
    .wr_en(tx_valid && tx_ready),
    .wr_data(tx_data),
    .rd_en(!tx_fifo_empty && tx_fsm_ready),
    .rd_data(tx_fifo_rd_data),
    .full(tx_fifo_full),
    .empty(tx_fifo_empty),
    .overflow(tx_overflow)
);

//instantiate tx
tx_fsm tx_inst (
    .clk(clk),
    .reset(reset),
    .tick(baud_tx),
    .tx_valid(!tx_fifo_empty),
    .tx_data(tx_fifo_rd_data),
    .tx_ready(tx_fsm_ready),
    .txd(txd)
);

endmodule
