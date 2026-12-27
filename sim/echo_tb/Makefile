SIM ?= icarus
TOPLEVEL_LANG ?= verilog

VERILOG_SOURCES += $(PWD)/../../sources/echo_demo.sv
VERILOG_SOURCES += $(PWD)/../../sources/uart.sv
VERILOG_SOURCES += $(PWD)/../../sources/baud_gen.sv
VERILOG_SOURCES += $(PWD)/../../sources/rx.sv
VERILOG_SOURCES += $(PWD)/../../sources/tx.sv
VERILOG_SOURCES += $(PWD)/../../sources/fifo.sv

TOPLEVEL = echo_demo
MODULE = echo_tb
COMPILE_ARGS += -g2012

include $(shell cocotb-config --makefiles)/Makefile.sim
