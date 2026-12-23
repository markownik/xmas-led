# Builds xmas.hex for an ATtiny402 with the AVR compiler that comes with the Arduino IDE.
# make          build
# make test     check the patterns against the simulator
# make flash-pickit4                         program with an MPLAB PICkit 4
# make flash PORT=/dev/cu.usbserial-XXXX     program through a USB-serial adapter (SerialUPDI)
TC      ?= $(HOME)/Library/Arduino15/packages/arduino/tools/avr-gcc/7.3.0-atmel3.6.1-arduino7/bin
MCU      = attiny402
CFLAGS   = -mmcu=$(MCU) -Os -std=gnu11 -Wall -Wextra -ffunction-sections -fdata-sections
LDFLAGS  = -mmcu=$(MCU) -Wl,--gc-sections
AVRDUDE ?= avrdude
PORT    ?= /dev/cu.usbserial-0001

xmas.hex: xmas.elf
	$(TC)/avr-objcopy -O ihex -R .eeprom -R .fuse $< $@
	$(TC)/avr-size $<

xmas.elf: main.c patterns.c patterns.h cos_table.h
	$(TC)/avr-gcc $(CFLAGS) $(LDFLAGS) -o $@ main.c patterns.c

test:
	./test/compare.sh

# Needs avrdude 7.1 or newer (the one inside the Arduino IDE is too old for serialupdi).
flash: xmas.hex
	$(AVRDUDE) -c serialupdi -P $(PORT) -p t402 -U flash:w:xmas.hex:i

# With an MPLAB PICkit 4 in AVR mode (README, step 4). It connects over USB, so no port is given.
flash-pickit4: xmas.hex
	$(AVRDUDE) -c pickit4_updi -p t402 -U flash:w:xmas.hex:i

clean:
	rm -f xmas.elf xmas.hex

.PHONY: test flash flash-pickit4 clean
