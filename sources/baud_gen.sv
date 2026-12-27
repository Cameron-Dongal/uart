
module baud_gen #(
    parameter int unsigned CLK_FREQ = 100_000_000,
    parameter int unsigned BAUD_RATE = 115_200
)(
    input wire clk,
    input wire reset,
    output logic baud = 1'b0
);

    localparam int unsigned ACC_W = 32;
    localparam logic [63:0] INC_FULL = (64'(BAUD_RATE) << ACC_W) / 64'(CLK_FREQ);
    localparam logic [ACC_W-1:0] INC = INC_FULL[ACC_W-1:0];

    logic [ACC_W:0] acc = '0;

    always_ff @(posedge clk) begin
        if (reset) begin
            acc  <= '0;
            baud <= 1'b0;
        end else begin
            acc  <= {1'b0, acc[ACC_W-1:0]} + {1'b0, INC};
            baud <= acc[ACC_W];
        end
    end


endmodule





