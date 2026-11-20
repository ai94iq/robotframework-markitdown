*** Settings ***
Documentation       XLSX conversion and the sheet keywords.
Resource            resources/common.resource


*** Variables ***
${WORKBOOK}         ${FIXTURES}${/}invoice.xlsx


*** Test Cases ***
Sheet Names Come In Workbook Order
    ${names}    Get Sheet Names    ${WORKBOOK}
    VAR    @{expected}    Summary    Items
    Lists Should Be Equal    ${names}    ${expected}

Whole Number Float Reads As Integer Text
    ${rows}    Get Sheet As Table    ${WORKBOOK}    Summary
    Should Be Equal    ${rows}[0][Total]    0

Empty Cell Reads As Blank Not NaN
    ${rows}    Get Sheet As Table    ${WORKBOOK}    Summary
    Should Be Empty    ${rows}[1][Total]

Decimal Value Is Kept
    ${rows}    Get Sheet As Table    ${WORKBOOK}    Items
    Length Should Be    ${rows}    1
    Should Be Equal    ${rows}[0][Price]    3.5

Unknown Sheet Fails
    Run Keyword And Expect Error    EQUALS:Sheet 'Totals' not found, sheets are ['Summary', 'Items']
    ...    Get Sheet As Table    ${WORKBOOK}    Totals
