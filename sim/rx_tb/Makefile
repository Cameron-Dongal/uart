SIM ?= icarus
TOPLEVEL_LANG ?= verilog

# Path to your SystemVerilog source files
VERILOG_SOURCES += $(PWD)/../../sources/rx.sv

# Name of the top-level SystemVerilog module
TOPLEVEL = rx_fsm

# Name of your Python test file (without .py)
MODULE = rx_tb

# Enable SystemVerilog support in Icarus Verilog
COMPILE_ARGS += -g2012

include $(shell cocotb-config --makefiles)/Makefile.sim
