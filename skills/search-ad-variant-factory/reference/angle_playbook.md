# Angle playbook

How to turn facts into headlines and descriptions that are different from each other. Each angle below needs a fact
of its kind. If the facts have none, the angle is skipped, never filled.

## Headlines (30 characters)

Google shows up to three headlines together in any order. So each headline must make sense alone and next to any
other. No headline should depend on the one before it ("And we're fast too").

| Angle | Needs a fact about | Pattern | Example from a fact |
|---|---|---|---|
| Name | the business name | the name as written | "Breezeway Aircon Care" |
| Service | what they sell | service + who for | "Aircon Servicing for Homes" |
| Service list | two or three services | A and B / A, B and C | "Chemical Wash and Gas Top-Up" |
| Area | where they work | Serving A and B / Service in A | "Serving Tampines and Bedok" |
| How the work is done | a step, a material, a check | the step, plainly | "Every Filter Cleaned" |
| When | opening days or hours | Open <days> | "Open Monday to Saturday" |
| How to reach | WhatsApp, a form, a booking page | verb + channel | "WhatsApp Us for a Quote" |
| Price | an exact price in the facts | <service> from S$<price> | only if the facts hold the price and "from" |
| Offer | an offer with terms and end date | <offer> until <date> | only with both in the facts |
| Proof | a count or a review the owner confirms | <count> <thing> | "4.8 Stars on Google" only if the facts say so, with the date |
| Time in business | a year founded | Since <year> | only if the facts hold the year |

Rules for headlines:

1. **Use the source's words.** If the site says "chemical wash", the headline says "chemical wash", not "deep
   clean". Customers search for the words they know, and the owner's words are the ones the facts prove.
2. **One idea per headline.** "Aircon Servicing, Tampines, Open Sat" crams three and reads like a list.
3. **Title case or sentence case, the same in every line.** Pick one with the owner and keep it.
4. **The area angle is worth two or three lines** when the business serves several areas, because people search
   "aircon servicing Bedok". Each area line is a real variant.
5. **Count before you write the fifteenth.** If the honest list ends at nine, stop at nine.

## Descriptions (90 characters)

Up to two show, in any order, under any headlines. Each is a full sentence, or two short ones, that makes sense
alone.

| Angle | Pattern | Example |
|---|---|---|
| What and where | <services> for <who> in <areas>. | "Aircon servicing, chemical wash and gas top-up for homes in Tampines, Bedok and Pasir Ris." |
| How the work is done + reach | <step>. <verb> us for <thing>. | "Our technicians clean every filter and drain pipe. WhatsApp us for a quote." |
| When + reach | Open <days>, <hours>. <verb> us. | "Open Monday to Saturday, 9am to 6pm. Send us a WhatsApp message for a quote." |
| Price + terms | <service> from S$<price> <terms>. | only with the price and terms in the facts |

End at least one description with what the customer should do next, using the channel the facts name. Do not
invent a reason to act now.

## Display paths (15 characters each)

The words after the domain in the shown link. Use the main service and the area or the second service, in lower
case with hyphens instead of spaces: `aircon/servicing`, `aircon/tampines`. They do not change the page the ad opens.
A path is not a claim, but it still must not name a service or area the facts do not hold.

## Brand voice

Before writing, read the voice file and say back in one line how it will change the lines ("plain words, 'homes'
not 'residential units', no exclamation marks"). If the voice file and the facts disagree ("say we are the best"
in the voice file, no proof in the facts), the facts win and the owner is told.

## Ad groups

One ad group per main service or per area, when the facts give more than one. Each gets its own lines and its own
final URL if the site has a page for it; otherwise the home page. Never write lines for an ad group whose service is
not in the facts.

## The second round

When the owner comes back with new facts (a price list, an offer with an end date, a review count they confirm), add
them to `facts.md` with the date and write only the new angles. Keep the lines that passed; they are still true.
