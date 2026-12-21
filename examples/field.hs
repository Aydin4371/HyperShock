# Run in the project directory with python hypershock.py -f examples/field.hs
LOAD examples/default.hs
RUN
SWEEP EN 80 200 10
WRITE output/field.csv
PLOT output/field.png
