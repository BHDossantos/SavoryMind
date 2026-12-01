import Head from "next/head";
import Link from "next/link";
import { OPERATOR, LEGAL_UPDATED } from "../../lib/legal";

const h2 = "text-xl font-semibold text-gray-900";
const link = "text-blue-600";

export default function TermsOfService() {
  return (
    <>
      <Head>
        <title>Terms of Service — SavoryMind</title>
        <meta
          name="description"
          content="Terms governing SavoryMind subscriptions for restaurants and free diner accounts: who operates the service, billing in euros, cancellation, refunds and governing law."
        />
      </Head>
      <div className="min-h-screen bg-white">
        <div className="max-w-3xl mx-auto px-6 py-12">
          <Link href="/" className="text-sm text-gray-500 hover:text-gray-700">← Home</Link>

          <h1 className="text-3xl font-bold mt-6 mb-2">Terms of Service</h1>
          <p className="text-sm text-gray-500 mb-8">Last updated: {LEGAL_UPDATED}</p>

          <div className="prose prose-sm max-w-none text-gray-700 space-y-6">

            <section>
              <h2 className={h2}>1. Who we are</h2>
              <p>
                SavoryMind ("SavoryMind", "we", "us") is a restaurant software service operated by{" "}
                <strong>{OPERATOR.name}</strong>, {OPERATOR.description}. These Terms of Service are an
                agreement between you and {OPERATOR.name}.
              </p>
              <p className="mt-3">
                Registered business address: {OPERATOR.registeredAddress}
              </p>
              <p className="mt-3">
                Contact: <a href={`mailto:${OPERATOR.email}`} className={link}>{OPERATOR.email}</a>
                {" "}· Privacy and data requests:{" "}
                <a href={`mailto:${OPERATOR.privacyEmail}`} className={link}>{OPERATOR.privacyEmail}</a>
                {" "}· Website: savorymind.net
              </p>
            </section>

            <section>
              <h2 className={h2}>2. What SavoryMind is</h2>
              <p>
                SavoryMind is software for restaurants, starting in Rome. Restaurants pay a subscription
                to use it for online bookings and table status, guest reminders, food-waste and loss
                tracking, menu and margin analysis, staff tools, review and feedback analysis, and
                AI-assisted suggestions and reports.
              </p>
              <p className="mt-3">
                Diners can use SavoryMind free of charge to discover restaurants and make bookings.
                Diners are never charged for a booking: the subscription and per-party fees below are
                paid by the restaurant, not by its guests.
              </p>
              <p className="mt-3">
                By creating an account, starting a trial, subscribing or otherwise using SavoryMind on the
                web at savorymind.net or in our mobile app, you agree to these terms. If you don't agree,
                please don't use the service.
              </p>
            </section>

            <section>
              <h2 className={h2}>3. Accounts</h2>
              <ul className="list-disc pl-6 space-y-1">
                <li>Restaurant accounts and paid plans are for businesses only. You must be at least 18
                  and have authority to bind the restaurant or company you sign up for. "You" then means
                  that business.</li>
                <li>Free diner accounts require you to be at least 14 years old.</li>
                <li>Give accurate information, including your business name and billing details, and keep
                  it up to date.</li>
                <li>Keep your password and sign-in methods secret. You're responsible for activity under
                  your account, including by staff you invite.</li>
              </ul>
            </section>

            <section>
              <h2 className={h2}>4. Plans and prices for restaurants</h2>
              <p>All prices are in euros (EUR). VAT and other taxes are added where the law requires.</p>
              <ul className="list-disc pl-6 space-y-2 mt-3">
                <li><strong>SavoryMind plan:</strong> €69 per month, or €690 per year paid upfront, per
                  venue. A venue is one location with its own kitchen and staff.</li>
                <li><strong>Per seated party:</strong> €2 for each party that booked through SavoryMind's
                  own discovery channels and was actually seated at your venue. There is no fee for
                  diners who book through your own website, Google or Instagram, and no fee for no-shows
                  or cancellations. Per-party fees are counted per calendar month and invoiced monthly
                  in arrears, together with the list of parties they relate to.</li>
                <li><strong>Founding offer (until 31 December 2026, first 10 restaurants):</strong> €149
                  paid upfront covers January, February and March 2027 at that locked price. If
                  bookings are not live at your venue on 1 January 2027, we refund the full €149. When
                  the founding period ends, you move to the standard plan only if you choose to.</li>
                <li><strong>Free trial:</strong> new restaurants can try the monthly plan free for 30
                  days. No card is needed to start, and nothing is charged automatically when the
                  trial ends: you only pay if you then choose a plan. If during the trial we don't
                  identify at least €500 a month in recoverable losses at your venue, we'll tell you
                  plainly and you owe nothing.</li>
              </ul>
              <p className="mt-3">
                The price that applies to you is the one shown on our pricing page and at checkout when
                you subscribe. We may change prices for future billing periods with at least 30 days'
                notice by email; if you don't accept the change, you can cancel before it takes effect.
              </p>
            </section>

            <section>
              <h2 className={h2}>5. Billing and renewal</h2>
              <ul className="list-disc pl-6 space-y-1">
                <li>Card payments are processed by Stripe. We never see or store your full card number.</li>
                <li>Monthly plans renew automatically each month and annual plans each year, charged at
                  the start of each period, until you cancel.</li>
                <li>If a payment fails, we'll let you know and try again. If it still can't be collected,
                  we may pause paid features until the balance is paid.</li>
                <li>Receipts and invoices are available in your account or by email on request.</li>
              </ul>
            </section>

            <section>
              <h2 className={h2}>6. Cancellation and refunds</h2>
              <p>
                You can cancel at any time from the billing section of your account or by emailing{" "}
                <a href={`mailto:${OPERATOR.email}`} className={link}>{OPERATOR.email}</a>, with no
                penalty. Cancellation stops the next renewal; your plan keeps working until the end of the
                period you've already paid for. Full details, including when we refund, are in our{" "}
                <Link href="/legal/refunds" className={link}>Cancellation and Refund Policy</Link>, which
                forms part of these terms.
              </p>
            </section>

            <section>
              <h2 className={h2}>7. Your content and data</h2>
              <p>
                You own the bookings, guest lists, menus, sales exports, inventory data, reviews, photos
                and other content you add ("Your Content"). You give us a non-exclusive, royalty-free
                licence to store and process Your Content only as needed to run, secure and improve the
                service for you. We don't claim ownership of Your Content and we don't sell it.
              </p>
              <p className="mt-3">
                When a restaurant uses SavoryMind to manage its guests' bookings, the restaurant decides
                why that guest data is processed and we process it on the restaurant's behalf. How we
                handle personal data is explained in our{" "}
                <Link href="/legal/privacy" className={link}>Privacy Policy</Link>. You can export or
                delete your data as described there and on our{" "}
                <Link href="/legal/account-deletion" className={link}>account deletion page</Link>.
              </p>
            </section>

            <section>
              <h2 className={h2}>8. AI features</h2>
              <p>
                Some features use AI (Anthropic's Claude) to produce suggestions, estimates, reports and
                training material. AI output is generated automatically and can be wrong or incomplete.
                Estimates of losses or savings are indications, not guarantees. Check AI output before
                relying on it for business, legal, food-safety or employment decisions.
              </p>
            </section>

            <section>
              <h2 className={h2}>9. Acceptable use</h2>
              <p>You agree not to:</p>
              <ul className="list-disc pl-6 space-y-1">
                <li>use the service for anything illegal, or to send spam to guests;</li>
                <li>submit false reviews, fake bookings or fabricated sales or inventory data, or
                  manipulate per-party counts;</li>
                <li>access other accounts, restaurants' data or our infrastructure without permission;</li>
                <li>upload content that is defamatory, harassing, infringes others' rights or contains
                  malicious code;</li>
                <li>scrape the service or use bots outside our published APIs and rate limits;</li>
                <li>resell or sublicense the service without our written permission.</li>
              </ul>
              <p className="mt-3">
                We may suspend or close accounts that seriously or repeatedly break these rules. Where
                reasonable we'll warn you first and give you a chance to fix the problem.
              </p>
            </section>

            <section>
              <h2 className={h2}>10. Connected services</h2>
              <p>
                Optional connections (for example Google or Apple sign-in, Spotify, or importing data
                from your POS) are also subject to those providers' terms. We're not responsible for
                changes those providers make that affect a connected feature.
              </p>
            </section>

            <section>
              <h2 className={h2}>11. Availability and changes to the service</h2>
              <p>
                We work to keep SavoryMind available and secure, but we can't promise it will be
                uninterrupted or error-free. We may improve or change features. If we remove a core
                feature of a paid plan, we'll tell you in advance and you may cancel and receive a
                pro-rata refund of any prepaid, unused period.
              </p>
            </section>

            <section>
              <h2 className={h2}>12. Liability</h2>
              <p>
                Nothing in these terms limits liability for wilful misconduct or gross negligence, for
                death or personal injury caused by negligence, or any other liability that can't be
                limited by law, including mandatory consumer rights.
              </p>
              <p className="mt-3">
                Otherwise, we're not liable for indirect or consequential losses, such as lost profits,
                lost revenue or lost data, and our total liability for all claims in any 12-month period
                is limited to the greater of the fees you paid us in that period or €100.
              </p>
            </section>

            <section>
              <h2 className={h2}>13. Ending the agreement</h2>
              <p>
                You can stop using SavoryMind and close your account at any time. We may end this
                agreement with 30 days' notice, or immediately for a serious breach of these terms. If
                we end a paid plan without cause, we refund the unused, prepaid part of it. Sections 7,
                12 and 15 continue to apply after the agreement ends.
              </p>
            </section>

            <section>
              <h2 className={h2}>14. Changes to these terms</h2>
              <p>
                We may update these terms. The "Last updated" date shows the latest version. We'll
                tell you about material changes by email or in the app at least 30 days before they
                take effect. If you don't agree, you can cancel before then.
              </p>
            </section>

            <section>
              <h2 className={h2}>15. Governing law and disputes</h2>
              <p>
                These terms are governed by Italian law. For restaurants and other business customers,
                the courts of Rome, Italy have exclusive jurisdiction. If you use SavoryMind as a
                consumer, you keep the protection of the mandatory laws of the country where you live
                and may bring proceedings in your local courts. If any part of these terms is found
                unenforceable, the rest still applies.
              </p>
            </section>

            <section>
              <h2 className={h2}>16. Contact</h2>
              <p>
                Questions about these terms, billing or your account: email{" "}
                <a href={`mailto:${OPERATOR.email}`} className={link}>{OPERATOR.email}</a>.
              </p>
            </section>

          </div>
        </div>
      </div>
    </>
  );
}
