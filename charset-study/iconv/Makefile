CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra -std=c99

UNAME_S := $(shell uname -s)
ICONV_LIBS :=

ifeq ($(UNAME_S),Darwin)
ICONV_LIBS := -liconv
endif

iconv_tool: iconv_tool.c
	$(CC) $(CFLAGS) -o $@ $< $(ICONV_LIBS)

clean:
	rm -f iconv_tool

.PHONY: clean
