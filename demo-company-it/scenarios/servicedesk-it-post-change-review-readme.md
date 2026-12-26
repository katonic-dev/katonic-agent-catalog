# Note for README.md: IT Post-Change Review

Things to know

- `get_post_change_review` gives one made change whole with each rule IT-PC-1 to IT-PC-5 measured. Work that ends exactly at the planned end keeps to it; an incident counts when it is on one of the change's configuration items and began in the 3 days after the work ended, exactly 3 days included; an emergency change raised after its work began has a planned time the rules hold nothing for; a change not yet made, or whose 3 days have not ended, answers 409 on the read, on the save of a review and on the list of its reviews.
