PYTHON ?= python3
PDFS = main.pdf publication.pdf simple_cv.pdf
JOBS = main publication simple_cv

.PHONY: all clean
.DELETE_ON_ERROR:
.SECONDARY: publication.tex simple_cv.tex

all: $(PDFS) ../static/kawaharazuka-cv.pdf

publication.tex: main.tex split_cv.py
	$(PYTHON) split_cv.py main.tex $@ --part publication

simple_cv.tex: main.tex split_cv.py
	$(PYTHON) split_cv.py main.tex $@ --part simple_cv

%.pdf: %.tex
	platex -interaction=nonstopmode -halt-on-error $<
	platex -interaction=nonstopmode -halt-on-error $<
	dvipdfmx -o $@ $*.dvi

../static/kawaharazuka-cv.pdf: main.pdf
	cp $< $@

clean:
	$(RM) $(foreach job,$(JOBS),$(addprefix $(job),.aux .dvi .log .out)) publication.tex simple_cv.tex
