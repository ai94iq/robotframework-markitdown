*** Settings ***
Documentation       PDF field checks: converted text and AcroForm values.
Resource            resources/common.resource


*** Test Cases ***
Blank Text Field Passes
    [Documentation]    A text-only PDF with an empty Total Amount passes the blank check.
    Pdf Field Should Be Blank    ${FIXTURES}${/}contract_text_blank.pdf    Total Amount

Filled Text Field Fails
    [Documentation]    A text-only PDF with a Total Amount fails the blank check.
    Run Keyword And Expect Error    Field 'Total Amount' is not blank, found '250'
    ...    Pdf Field Should Be Blank    ${FIXTURES}${/}contract_text_filled.pdf    Total Amount

Blank Form Field Passes
    [Documentation]    An AcroForm PDF with an empty Total Amount field passes the blank check.
    Pdf Field Should Be Blank    ${FIXTURES}${/}contract_form_blank.pdf    Total Amount

Filled Form Field Fails
    [Documentation]    An AcroForm PDF with a filled Total Amount field fails the blank check.
    Run Keyword And Expect Error    Field 'Total Amount' is not blank, found '250'
    ...    Pdf Field Should Be Blank    ${FIXTURES}${/}contract_form_filled.pdf    Total Amount

Field Value From Converted Text
    [Documentation]    Get Field Value and Field Should Be read the converted PDF text.
    ${markdown}    Convert File To Markdown    ${FIXTURES}${/}contract_text_filled.pdf
    ${value}    Get Field Value    ${markdown}    Total Amount
    Should Be Equal    ${value}    250
    Field Should Be    ${markdown}    Total Amount    250

Missing Field Fails
    [Documentation]    A label that is not in the document fails with the label and an excerpt.
    ${markdown}    Convert File To Markdown    ${FIXTURES}${/}contract_text_blank.pdf
    Run Keyword And Expect Error    Field 'Grand Total' not found.*
    ...    Get Field Value    ${markdown}    Grand Total

PDF Over Character Limit Fails
    [Documentation]    A PDF over the total character limit is refused until the limits are reset.
    [Teardown]    Set Pdf Limits
    Set Pdf Limits    max_total_chars=5
    Run Keyword And Expect Error    *total character limit*
    ...    Convert File To Markdown    ${FIXTURES}${/}contract_text_filled.pdf
    Set Pdf Limits
    ${markdown}    Convert File To Markdown    ${FIXTURES}${/}contract_text_filled.pdf
    Markdown Should Contain    ${markdown}    Total Amount

Repeated Field Picks Occurrence
    [Documentation]    Get Field Value returns the nth match of a repeated label.
    ${value}    Get Field Value    Fee: 5${\n}Fee: 7    Fee    occurrence=2
    Should Be Equal    ${value}    7
    Run Keyword And Expect Error    Field 'Fee' occurrence 3 not found, 2 found
    ...    Get Field Value    Fee: 5${\n}Fee: 7    Fee    occurrence=3
