module tx_fsm (
    input wire clk,
    input wire reset,     
    input wire tick, 

    input wire tx_valid,   // upstream has a byte for us
    input wire [7:0] tx_data,
    output wire tx_ready,   //can accept a byte this cycle

   
    output logic txd = 1'b1         // registered, idles high
);

typedef enum logic [1:0]{
    IDLE,
    START,
    DATA,
    STOP
} state_t;

state_t state = IDLE;

logic [7:0] hold_data = 8'b0;
logic hold_valid = 1'b0;
logic [2:0] count = 3'b0;
logic [7:0] shift_reg = 8'b0;

assign tx_ready = ~hold_valid;

always_ff @(posedge clk) begin
    if (reset) begin
        state <= IDLE;
        count <= 3'b0;
        shift_reg <= 8'b0;
        hold_valid <= 1'b0;
        txd <= 1'b1;
    end else begin
        if (tx_valid && tx_ready) begin
            hold_data <= tx_data;
            hold_valid <= 1'b1;
        end

        if (tick) begin
            case (state)
                IDLE: begin
                    if (hold_valid) begin
                        state <= START;
                        shift_reg <= hold_data;
                        hold_valid <= 1'b0;
                        txd <= 1'b0;
                    end
                end
                START: begin
                    state <= DATA;
                    count <= 3'b0;
                    txd <= shift_reg[0];
                end
                DATA:begin
                    if (count < 7) begin
                        count <= count + 1;
                        txd <= shift_reg[count + 1];
                    end else if (count == 7) begin
                        state <= STOP;
                        txd <= 1'b1;
                    end
                end
                STOP: begin
                    if (hold_valid) begin
                        state <= START;
                        shift_reg <= hold_data;
                        hold_valid <= 1'b0;
                        txd <= 1'b0;
                    end else begin
                        state <= IDLE;
                        txd <= 1'b1;
                    end
                end  
                default: begin
                    state <= IDLE;
                    txd <= 1'b1;
                end   
            endcase
        end
    end
end


endmodule
