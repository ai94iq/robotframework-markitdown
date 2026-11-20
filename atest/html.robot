*** Settings ***
Documentation       HTML conversion and the text assertion keywords.
Resource            resources/common.resource
Suite Setup         Convert Page Fixture


*** Test Cases ***
Heading Converts To Markdown Heading
    Markdown Should Contain    ${PAGE}    \# Onboarding Contract

Text Match Ignores Case When Asked
    Markdown Should Contain    ${PAGE}    customer: ANA LIMA    ignore_case=True

Text Match Is Case Sensitive By Default
    Run Keyword And Expect Error    Markdown does not contain 'customer: ANA LIMA'. Closest lines:*
    ...    Markdown Should Contain    ${PAGE}    customer: ANA LIMA

Missing Text Fails With Custom Message
    Run Keyword And Expect Error    custom failure
    ...    Markdown Should Contain    ${PAGE}    Refund    msg=custom failure

Absent Text Passes Should Not Contain
    Markdown Should Not Contain    ${PAGE}    <script>

Present Text Fails Should Not Contain
    Run Keyword And Expect Error    Markdown contains 'Ana Lima'. Found at:*
    ...    Markdown Should Not Contain    ${PAGE}    Ana Lima

Regexp Returns The Matched Text
    ${match}    Markdown Should Match Regexp    ${PAGE}    ^Customer: .+$
    Should Be Equal    ${match}    Customer: Ana Lima

Regexp Without Match Fails
    Run Keyword And Expect Error    Markdown does not match '^Invoice \\d+$'. Closest lines:*
    ...    Markdown Should Match Regexp    ${PAGE}    ^Invoice \\d+$

Table Rows Are Keyed By Header
    ${rows}    Get Table From Markdown    ${PAGE}    header=Amount
    Length Should Be    ${rows}    2
    Should Be Equal    ${rows}[0][Item]    Setup
    Should Be Equal    ${rows}[0][Amount]    100

Empty Table Cell Reads As Empty String
    ${cell}    Get Table Cell    ${PAGE}    1    Amount
    Should Be Empty    ${cell}

Table Cell By Column Number
    ${cell}    Get Table Cell    ${PAGE}    0    0
    Should Be Equal    ${cell}    Setup

Unknown Column Fails
    Run Keyword And Expect Error    EQUALS:Column 'Tax' not found, columns are ['Item', 'Amount']
    ...    Get Table Cell    ${PAGE}    0    Tax

Row Past The End Fails
    Run Keyword And Expect Error    Row 2 is out of range, the table has 2 rows
    ...    Get Table Cell    ${PAGE}    2    Amount

Table Index Past The End Fails
    Run Keyword And Expect Error    Table index 1 is out of range, the Markdown has 1 tables
    ...    Get Table From Markdown    ${PAGE}    index=1

Unknown Header Fails
    Run Keyword And Expect Error    No table has a column named 'Tax'
    ...    Get Table From Markdown    ${PAGE}    header=Tax


*** Keywords ***
Convert Page Fixture
    ${markdown}    Convert File To Markdown    ${FIXTURES}${/}page.html
    VAR    ${PAGE}    ${markdown}    scope=SUITE
