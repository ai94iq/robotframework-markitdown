*** Settings ***
Documentation       DOCX conversion: paragraphs and a table without a header row.
Resource            resources/common.resource
Suite Setup         Convert Docx Fixture


*** Test Cases ***
Paragraph Text Converts
    Markdown Should Contain    ${DOC}    Reference: ORD-7

Empty Header Row Is Kept In Raw Tables
    ${tables}    Get Tables From Markdown    ${DOC}
    Length Should Be    ${tables}    1
    VAR    @{expected}    Product    Qty    Price
    Lists Should Be Equal    ${tables}[0][1]    ${expected}

First Non Empty Row Serves As Header
    ${cell}    Get Table Cell    ${DOC}    0    2
    Should Be Equal    ${cell}    3.50

Empty Cell Reads As Empty String
    ${cell}    Get Table Cell    ${DOC}    1    1
    Should Be Empty    ${cell}

Column Number Past The End Fails
    Run Keyword And Expect Error    EQUALS:Column '3' not found, columns are ['Product', 'Qty', 'Price']
    ...    Get Table Cell    ${DOC}    0    3


*** Keywords ***
Convert Docx Fixture
    ${markdown}    Convert File To Markdown    ${FIXTURES}${/}table.docx
    VAR    ${DOC}    ${markdown}    scope=SUITE
