TOP     := echo_demo
PART    := xc7a100tcsg324-1
FAMILY  := artix7
BOARD   := nexys_a7_100

OPENXC7 := /opt/openxc7
CHIPDB  := $(OPENXC7)/share/nextpnr/chipdb-$(PART).bin
DB_ROOT := $(OPENXC7)/share/nextpnr/prjxray-db/$(FAMILY)
PART_FILE := $(DB_ROOT)/$(PART)/part.yaml

XDC     := nexys-a7-100t.xdc
SRCS    := ../sources/echo_demo.sv \
           ../sources/uart.sv \
           ../sources/baud_gen.sv \
           ../sources/rx.sv \
           ../sources/tx.sv \
           ../sources/fifo.sv

BUILD   := build
JSON    := $(BUILD)/$(TOP).json
FASM    := $(BUILD)/$(TOP).fasm
FRAMES  := $(BUILD)/$(TOP).frames
BIT     := $(BUILD)/$(TOP).bit

.PHONY: all flash clean

all: $(BIT)

$(BUILD):
	mkdir -p $(BUILD)

$(JSON): $(SRCS) | $(BUILD)
	$(OPENXC7)/bin/yosys -p "read_verilog -sv $(SRCS); synth_xilinx -flatten -abc9 -arch xc7 -top $(TOP); write_json $(JSON)"

$(FASM): $(JSON) $(XDC)
	$(OPENXC7)/bin/nextpnr-xilinx --chipdb $(CHIPDB) --xdc $(XDC) --json $(JSON) --fasm $(FASM)

$(FRAMES): $(FASM)
	$(OPENXC7)/venv/bin/fasm2frames --db-root $(DB_ROOT) --part $(PART) $(FASM) > $(FRAMES)

$(BIT): $(FRAMES)
	$(OPENXC7)/bin/xc7frames2bit --part_file $(PART_FILE) --part_name $(PART) --frm_file $(FRAMES) --output_file $(BIT)

flash: $(BIT)
	openFPGALoader -b $(BOARD) $(BIT)

clean:
	rm -rf $(BUILD)
