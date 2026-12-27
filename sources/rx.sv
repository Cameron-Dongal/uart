module rx_fsm (
    input wire clk,
    input wire reset,
    input wire os_tick,

    input wire rxd,

    output logic [7:0] rx_data = 8'b0,
    output logic rx_valid = 1'b0,
    output logic framing_error = 1'b0
);

typedef enum logic [1:0] {
    IDLE,
    START,
    DATA,
    STOP
} state_t;

state_t state = IDLE;

logic rxd_sync1 = 1'b1;
logic rxd_sync2 = 1'b1;
always_ff @(posedge clk) begin
    if (reset) begin
        rxd_sync1 <= 1'b1;
        rxd_sync2 <= 1'b1;
    end else begin
        rxd_sync1 <= rxd;
        rxd_sync2 <= rxd_sync1;
    end
end


logic [3:0] tick_cnt = 4'b0;  //count oversample ticks starting from center of previous bit
logic [2:0] bit_cnt = 3'b0;   // data bit index
logic [7:0] shreg = 8'b0;
logic samp_13 = 1'b0;
logic samp_14 = 1'b0;


wire maj_bit = (samp_13 & samp_14) | (samp_14 & rxd_sync2) | (samp_13 & rxd_sync2);

always_ff @(posedge clk) begin
    if (reset) begin
        state <= IDLE;
        tick_cnt <= 4'b0;
        bit_cnt <= 3'b0;
        shreg <= 8'b0;
        samp_13 <= 1'b0;
        samp_14 <= 1'b0;
        rx_data <= 8'b0;
        rx_valid <= 1'b0;
        framing_error <= 1'b0;
    end else begin
        rx_valid <= 1'b0;
        framing_error <= 1'b0;

        if (os_tick) begin
            case (state)
                IDLE: begin
                    if (rxd_sync2 == 1'b0) begin
                        state <= START;
                        tick_cnt <= 4'b0;
                    end
                end

                START: begin
                    if (tick_cnt == 4'd7) begin
                        if (rxd_sync2 == 1'b0) begin
                            state <= DATA;
                            tick_cnt <= 4'b0;
                            bit_cnt <= 3'b0;
                        end else begin
                            state <= IDLE;
                            tick_cnt <= 4'b0;
                        end
                    end else begin
                        tick_cnt <= tick_cnt + 1'b1;
                    end
                end

                DATA: begin
                    if (tick_cnt == 4'd13) begin
                        samp_13 <= rxd_sync2;
                        tick_cnt <= tick_cnt + 1'b1;
                    end else if (tick_cnt == 4'd14) begin
                        samp_14 <= rxd_sync2;
                        tick_cnt <= tick_cnt + 1'b1;
                    end else if (tick_cnt == 4'd15) begin
                        //center of current bit, shift into shreg
                        shreg <= {maj_bit, shreg[7:1]};
                        tick_cnt <= 4'b0;
                        if (bit_cnt == 3'd7) begin
                            state <= STOP;
                        end else begin
                            bit_cnt <= bit_cnt + 1'b1;
                        end
                    end else begin
                        tick_cnt <= tick_cnt + 1'b1;
                    end
                end

                STOP: begin
                    if (tick_cnt == 4'd13) begin
                        samp_13 <= rxd_sync2;
                        tick_cnt <= tick_cnt + 1'b1;
                    end else if (tick_cnt == 4'd14) begin
                        samp_14 <= rxd_sync2;
                        tick_cnt <= tick_cnt + 1'b1;
                    end else if (tick_cnt == 4'd15) begin
                        //leave at center of stop to catch potential back-to-back bitstreams
                        if (maj_bit == 1'b1) begin
                            rx_data <= shreg;
                            rx_valid <= 1'b1;
                        end else begin
                            framing_error <= 1'b1;
                        end
                        state <= IDLE;
                        tick_cnt <= 4'b0;
                    end else begin
                        tick_cnt <= tick_cnt + 1'b1;
                    end
                end

                default: begin
                    state <= IDLE;
                    tick_cnt <= 4'b0;
                end
            endcase
        end
    end
end

endmodule

