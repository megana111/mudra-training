// AI disclosure: this file was written with the help of Claude (an AI assistant from Anthropic), from my requirements. See DESIGN.md.

// script.js: JavaScript for the Learn page.
// It does two things:
//   1. Clicking a card shows or hides that card's meanings.
//   2. Typing in the search box hides cards that do not match.

// Wait until the whole page has loaded, so every element exists before we look for it.
document.addEventListener("DOMContentLoaded", function() {

    // ----- Part 1: click a card to show or hide its meanings -----

    // Select every card on the page. This gives us a list of elements.
    let cards = document.querySelectorAll(".mudra-card");

    // Go through the cards one at a time.
    for (let i = 0; i < cards.length; i++) {

        // Run this function whenever card number i is clicked.
        cards[i].addEventListener("click", function() {

            // Find the meanings div that is INSIDE this card.
            let meanings = cards[i].querySelector(".meanings");

            // If it is hidden (display is "none" or not set yet), show it.
            if (meanings.style.display == "block") {
                meanings.style.display = "none";
            }
            else {
                meanings.style.display = "block";
            }
        });
    }

    // ----- Part 2: search box -----

    // Find the search box by its id.
    let search = document.querySelector("#search");

    // Run this function every time the user types or deletes something in the box.
    search.addEventListener("input", function() {

        // Read what the user typed, in lowercase so capital letters do not matter.
        let typed = search.value.toLowerCase();

        // Select every column that holds a card.
        let columns = document.querySelectorAll(".mudra-col");

        // Check each column one at a time.
        for (let i = 0; i < columns.length; i++) {

            // Get ALL the text inside this column (name, English name, meanings), in lowercase.
            let text = columns[i].textContent.toLowerCase();

            // If the text contains what the user typed, show the column.
            // indexOf returns -1 when the typed text is not found.
            if (text.indexOf(typed) != -1) {
                columns[i].style.display = "block";
            }
            // Otherwise hide the column.
            else {
                columns[i].style.display = "none";
            }
        }
    });
});
