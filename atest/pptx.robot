*** Settings ***
Documentation       PPTX conversion: slide title and slide table.
Resource            resources/common.resource
Suite Setup         Convert Deck Fixture


*** Test Cases ***
Slide Title Converts To Heading
    Markdown Should Contain    ${DECK}    \# Quarterly Review

Slide Number Comment Is Kept
    Markdown Should Match Regexp    ${DECK}    ^<!-- Slide number: 1 -->$

Slide Table Rows Are Keyed By Header
    ${rows}    Get Table From Markdown    ${DECK}
    Should Be Equal    ${rows}[0][Sales]    120
    Should Be Empty    ${rows}[1][Sales]


*** Keywords ***
Convert Deck Fixture
    ${markdown}    Convert File To Markdown    ${FIXTURES}${/}deck.pptx
    VAR    ${DECK}    ${markdown}    scope=SUITE
