
module baud_gen #(
    parameter int unsigned CLK_FREQ = 100_000_000,
    parameter int unsigned BAUD_RATE = 115_200
)(
    input wire clk,
    input wire reset,
    output logic baud
);

//pulse output baud for one clock cycle every time counter rolls over

    localparam int unsigned MAX = (CLK_FREQ / BAUD_RATE) - 1;
    localparam int unsigned WIDTH = $clog2(MAX + 1);
    logic [WIDTH-1:0] counter;

    always_ff @(posedge clk) begin
        if (reset) begin
            counter <= '0;
            baud <= 1'b0;
        end else if (counter == WIDTH'(MAX)) begin
            counter <= '0;
            baud <= 1'b1;
        end else begin
            counter <= counter + 1'b1;
            baud <= 1'b0;
        end
    end


endmodule





