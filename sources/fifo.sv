module fifo #(
    parameter int unsigned WIDTH = 8,
    parameter int unsigned DEPTH = 16
) (
    input wire clk,
    input wire reset,

    input wire wr_en,
    input wire [WIDTH-1:0] wr_data,

    input wire rd_en,
    output wire [WIDTH-1:0] rd_data,

    output wire full,
    output wire empty,
    output logic overflow = 1'b0
);

localparam int unsigned PTR_W = $clog2(DEPTH);

logic [WIDTH-1:0] mem [0:DEPTH-1];
logic [PTR_W-1:0] wr_ptr = '0;
logic [PTR_W-1:0] rd_ptr = '0;
logic [PTR_W:0]   count = '0;

assign full = (count == DEPTH[PTR_W:0]);
assign empty = (count == '0);
assign rd_data = mem[rd_ptr];

wire write = wr_en && !full;
wire read = rd_en && !empty;

always_ff @(posedge clk) begin
    if (reset) begin
        wr_ptr <= '0;
        rd_ptr <= '0;
        count <= '0;
        overflow <= 1'b0;
    end else begin
        if (write) begin
            mem[wr_ptr] <= wr_data;
            wr_ptr <= wr_ptr + 1'b1;
        end else if (wr_en && full) begin
            overflow <= 1'b1;
        end

        if (read) begin
            rd_ptr <= rd_ptr + 1'b1;
        end

        case ({write, read})
            2'b10: count <= count + 1'b1;
            2'b01: count <= count - 1'b1;
            default: count <= count;
        endcase
    end
end

endmodule