import Head from "next/head";
import Link from "next/link";
import { OPERATOR, LEGAL_UPDATED } from "../../lib/legal";

const h2 = "text-xl font-semibold text-gray-900";
const link = "text-blue-600";

export default function RefundPolicy() {
  return (
    <>
      <Head>
        <title>Cancellation and Refund Policy — SavoryMind</title>
        <meta
          name="description"
          content="How to cancel a SavoryMind subscription and when we refund: monthly and annual plans, the founding offer, the free trial and per-party fees."
        />
      </Head>
      <div className="min-h-screen bg-white">
        <div className="max-w-3xl mx-auto px-6 py-12">
          <Link href="/" className="text-sm text-gray-500 hover:text-gray-700">← Home</Link>

          <h1 className="text-3xl font-bold mt-6 mb-2">Cancellation and Refund Policy</h1>
          <p className="text-sm text-gray-500 mb-8">Last updated: {LEGAL_UPDATED}</p>

          <div className="prose prose-sm max-w-none text-gray-700 space-y-6">

            <section>
              <p>
                This policy is part of the SavoryMind{" "}
                <Link href="/legal/terms" className={link}>Terms of Service</Link>. SavoryMind is operated
                by {OPERATOR.name}. All amounts are in euros.
              </p>
            </section>

            <section>
              <h2 className={h2}>1. How to cancel</h2>
              <p>
                Cancel any time from the billing section of your account, or email{" "}
                <a href={`mailto:${OPERATOR.email}`} className={link}>{OPERATOR.email}</a> from the
                address on your account. There is no cancellation fee and no minimum term.
              </p>
              <p className="mt-3">
                Cancelling stops the next renewal. Your plan keeps working until the end of the period
                you've already paid for, and you won't be charged again.
              </p>
            </section>

            <section>
              <h2 className={h2}>2. Monthly plan (€69 a month)</h2>
              <p>
                No refunds for part of a month that has already started. After you cancel, the plan runs
                to the end of the current month.
              </p>
            </section>

            <section>
              <h2 className={h2}>3. Annual plan (€690 a year)</h2>
              <p>
                Cancelling stops the next yearly renewal and the plan runs to the end of the paid year.
                The unused part of the year isn't refunded unless section 6 applies.
              </p>
            </section>

            <section>
              <h2 className={h2}>4. Founding offer (€149 for January to March 2027)</h2>
              <p>
                If bookings are not live at your venue on 1 January 2027, we refund the full €149. The
                founding period does not turn into a paid plan automatically: you continue after March
                2027 only if you choose a plan.
              </p>
            </section>

            <section>
              <h2 className={h2}>5. Free trial and per-party fees</h2>
              <ul className="list-disc pl-6 space-y-1">
                <li>The 30-day free trial needs no card and is never charged. You only pay if you choose a
                  plan afterwards.</li>
                <li>The €2 per seated party fee only applies to parties that booked through SavoryMind
                  and were actually seated. It is never charged for no-shows or cancellations. If you
                  think a party on your monthly statement shouldn't be there, tell us within 30 days of
                  the invoice and we'll credit or refund any fee charged in error.</li>
              </ul>
            </section>

            <section>
              <h2 className={h2}>6. When we always refund</h2>
              <ul className="list-disc pl-6 space-y-1">
                <li>You were charged twice, or charged after you cancelled.</li>
                <li>We end your paid plan without cause, or remove a core feature you paid for: we refund
                  the unused, prepaid part.</li>
                <li>The service was unavailable for a long period through our fault: we'll credit or
                  refund that period.</li>
              </ul>
            </section>

            <section>
              <h2 className={h2}>7. Diners</h2>
              <p>
                Making bookings and using a diner account is free. If we offer an optional paid plan for
                diners in the app, its price, billing period and any trial are shown before you pay. If
                you live in the European Union, you can withdraw from that purchase within 14 days for
                a full refund, and you can cancel any time with effect from the end of the current
                period.
              </p>
            </section>

            <section>
              <h2 className={h2}>8. How refunds are paid</h2>
              <p>
                Refunds go back to the card or payment method you paid with, through Stripe, usually
                within 5 to 10 business days of our approval, depending on your bank.
              </p>
            </section>

            <section>
              <h2 className={h2}>9. Contact</h2>
              <p>
                Billing questions and refund requests:{" "}
                <a href={`mailto:${OPERATOR.email}`} className={link}>{OPERATOR.email}</a>.
              </p>
            </section>

          </div>
        </div>
      </div>
    </>
  );
}
