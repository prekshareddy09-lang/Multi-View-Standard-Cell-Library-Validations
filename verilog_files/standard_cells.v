module INV_X1 (
    input A,
    output Y
);
    assign Y = ~A;
endmodule


module NAND2_X1 (
    input A,
    input B,
    output Y
);
    assign Y = ~(A & B);
endmodule


module NOR2_X1 (
    input A,
    input B,
    output Y
);
    assign Y = ~(A | B);
endmodule
