*** Settings ***
Documentation       Bytes conversion of text and CSV, encodings, and the input guards.
Resource            resources/common.resource
Test Teardown       Set Converter Options


*** Test Cases ***
CSV Bytes Convert To A Table
    ${data}    Convert To Bytes    name,qty\nPen,2\n
    ${markdown}    Convert Bytes To Markdown    ${data}    csv
    ${cell}    Get Table Cell    ${markdown}    0    qty
    Should Be Equal    ${cell}    2

Extension With Leading Dot Is Accepted
    ${data}    Convert To Bytes    name,qty\nPen,2\n
    ${markdown}    Convert Bytes To Markdown    ${data}    .csv
    Markdown Should Contain    ${markdown}    | Pen | 2 |

Plain Text Bytes Pass Through
    ${data}    Convert To Bytes    hello world
    ${markdown}    Convert Bytes To Markdown    ${data}    txt
    Markdown Should Contain    ${markdown}    hello world

Text Decodes With Given Encoding
    ${data}    Encode String To Bytes    caf\xe9    cp1252
    ${markdown}    Convert Bytes To Markdown    ${data}    txt    encoding=cp1252
    Markdown Should Contain    ${markdown}    caf\xe9

Bytes Over The Size Cap Fail
    Set Converter Options    max_bytes=4
    ${data}    Convert To Bytes    hello
    Run Keyword And Expect Error    ValueError: Document is 5 bytes, over the size cap of 4 bytes
    ...    Convert Bytes To Markdown    ${data}    txt

Bytes At The Size Cap Pass
    Set Converter Options    max_bytes=5
    ${data}    Convert To Bytes    hello
    ${markdown}    Convert Bytes To Markdown    ${data}    txt
    Markdown Should Contain    ${markdown}    hello

File Over The Size Cap Fails
    Set Converter Options    max_bytes=1
    Run Keyword And Expect Error    ValueError: Document is * bytes, over the size cap of 1 bytes
    ...    Convert File To Markdown    ${FIXTURES}${/}page.html

Zero Size Cap Is Refused
    Run Keyword And Expect Error    ValueError: max_bytes must be positive, got 0
    ...    Set Converter Options    max_bytes=0

Missing File Fails
    Run Keyword And Expect Error    ValueError: File does not exist: *nothing.txt
    ...    Convert File To Markdown    ${FIXTURES}${/}nothing.txt

Directory Is Refused
    Run Keyword And Expect Error    ValueError: Path is not a regular file: *fixtures
    ...    Convert File To Markdown    ${FIXTURES}

URL Is Refused
    Run Keyword And Expect Error    ValueError: URI strings are refused, give a local file path: 'https://example.com/a.html'
    ...    Convert File To Markdown    https://example.com/a.html
