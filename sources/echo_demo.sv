module echo_demo (
    input wire clk,
    input wire reset,
    input wire rxd,
    
    output wire txd,
    output logic [7:0] led_data = 8'b0,
    output logic led_overflow = 1'b0,
    output logic led_framing_error = 1'b0
);

//instantiate uart
logic [7:0] rx_data;
logic rx_valid;
logic tx_ready;
logic rx_overflow;
logic tx_overflow;
logic framing_error;
//echo
uart uart_inst (
    .clk(clk),
    .reset(reset),
    .rxd(rxd),
    .txd(txd),
    .rx_data(rx_data),
    .rx_valid(rx_valid),
    .rx_ready(tx_ready),
    .tx_ready(tx_ready),
    .tx_valid(rx_valid),
    .tx_data(rx_data),
    .rx_overflow(rx_overflow),
    .tx_overflow(tx_overflow),
    .framing_error(framing_error)
);

always_ff @(posedge clk) begin
    if (reset) begin
        led_data <= 8'b0;
        led_overflow <= 1'b0;
        led_framing_error <= 1'b0;
    end else begin
        if (rx_valid && tx_ready)
            led_data <= rx_data;
        if (rx_overflow || tx_overflow)
            led_overflow <= 1'b1;
        if (framing_error)
            led_framing_error <= 1'b1;
    end
end

endmodule
