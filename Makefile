SLIDE_SOURCES := slides.html riken.css $(wildcard figures/*.svg backgrounds/*.png tools/*)

all: slides.pdf

slides.pptx: $(SLIDE_SOURCES) PPT_BLUE.pptx
	python tools/build_pptx.py

slides.pdf: slides.pptx
	soffice --headless --convert-to pdf $<

.PHONY: all
